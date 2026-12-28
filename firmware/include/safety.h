#pragma once

#include <Arduino.h>
#include <stdint.h>
#include "config.h"

// ============================================================================
// Hardware E-Stop & Watchdog Safety State Machine
//
// Transition flow on timeout / soft fault:
//   ARMED --(host timeout or soft fault)--> SOFT_DAMPING --(1.5 s)--> LIMP_FAULT (IDLE)
//
// Transition flow on hardware E-stop:
//   ANY   --(E-stop asserted)-------------> ESTOP (immediate CAN ESTOP + IDLE)
// ============================================================================
enum class SafetyState : uint8_t {
    DISARMED     = 0,  // Power on, motors in IDLE waiting for host enable
    ARMED        = 1,  // Normal closed-loop control
    SOFT_DAMPING = 2,  // Controlled viscous collapse (tau = -kd * dq) before going limp
    LIMP_FAULT   = 3,  // Motors commanded IDLE after fault/timeout; requires CLEAR_ERRORS
    ESTOP        = 4,  // Hardware or software E-stop latched; requires release + CLEAR_ERRORS
};

class SafetySupervisor {
public:
    void begin() {
        pinMode(PIN_ESTOP_IN, INPUT_PULLUP);
        pinMode(PIN_STATUS_LED, OUTPUT);
        digitalWrite(PIN_STATUS_LED, LOW);
        state_ = SafetyState::DISARMED;
        last_host_rx_ms_ = 0;
        soft_damp_enter_ms_ = 0;
    }

    bool isHardwareEstopTriggered() const {
        const bool pin_high = (digitalRead(PIN_ESTOP_IN) == HIGH);
        return ESTOP_NC_LOGIC ? pin_high : !pin_high;
    }

    void feedHostWatchdog(uint32_t now_ms) {
        last_host_rx_ms_ = now_ms;
    }

    // Evaluate safety state each control tick.
    // Returns true if state transitioned on this tick.
    bool update(
        uint32_t now_ms,
        bool host_enable_req,
        bool host_soft_damp_req,
        bool host_sw_estop,
        bool host_clear_errors,
        uint16_t active_mask,
        uint16_t fault_mask,
        float vbus_v,
        bool enforce_host_watchdog
    ) {
        const SafetyState prev = state_;

        // 1. Hardware or software E-stop has highest priority
        if (isHardwareEstopTriggered() || host_sw_estop) {
            state_ = SafetyState::ESTOP;
            updateLed(now_ms);
            return state_ != prev;
        }

        // 2. Clear latched faults only when E-stop is physically released
        if (host_clear_errors && (state_ == SafetyState::ESTOP || state_ == SafetyState::LIMP_FAULT)) {
            state_ = SafetyState::DISARMED;
            updateLed(now_ms);
            return state_ != prev;
        }

        // 3. Voltage sanity check (only when a valid bus voltage reading exists)
        const bool vbus_fault = (vbus_v > 5.0f) && (vbus_v < VBUS_MIN_V || vbus_v > VBUS_MAX_V);

        // 4. Host command timeout check
        const bool host_timed_out =
            enforce_host_watchdog &&
            (last_host_rx_ms_ == 0 || (now_ms - last_host_rx_ms_) > HOST_WATCHDOG_MS);

        // 5. Actuator fault or missing required actuator while armed
        const bool actuator_fault = (fault_mask & EXPECTED_JOINT_MASK) != 0;
        const bool actuator_missing = (active_mask & EXPECTED_JOINT_MASK) != EXPECTED_JOINT_MASK;

        switch (state_) {
            case SafetyState::DISARMED:
                if (host_enable_req && !host_timed_out && !vbus_fault && !actuator_fault && !actuator_missing) {
                    state_ = SafetyState::ARMED;
                }
                break;

            case SafetyState::ARMED:
                if (host_soft_damp_req || host_timed_out || vbus_fault || actuator_fault || actuator_missing) {
                    state_ = SafetyState::SOFT_DAMPING;
                    soft_damp_enter_ms_ = now_ms;
                } else if (!host_enable_req) {
                    state_ = SafetyState::SOFT_DAMPING;
                    soft_damp_enter_ms_ = now_ms;
                }
                break;

            case SafetyState::SOFT_DAMPING:
                if ((now_ms - soft_damp_enter_ms_) >= SOFT_DAMPING_TO_LIMP_MS) {
                    // If host simply asked to disarm cleanly, return to DISARMED; otherwise latch LIMP_FAULT
                    if (!host_enable_req && !host_timed_out && !vbus_fault && !actuator_fault) {
                        state_ = SafetyState::DISARMED;
                    } else {
                        state_ = SafetyState::LIMP_FAULT;
                    }
                }
                break;

            case SafetyState::LIMP_FAULT:
            case SafetyState::ESTOP:
                // Latched until explicit clear_errors
                break;
        }

        updateLed(now_ms);
        return state_ != prev;
    }

    SafetyState state() const { return state_; }
    uint8_t stateCode() const { return static_cast<uint8_t>(state_); }

    // Clamp joint command to safe mechanical range with a soft virtual wall
    static float computeSafeJointTorque(
        uint8_t joint_idx,
        float q_des,
        float dq_des,
        float kp,
        float kd,
        float tau_ff,
        float q_meas,
        float dq_meas
    ) {
        const JointConfig& cfg = JOINT_CFG[joint_idx];
        float q_cmd = q_des;
        if (q_cmd < cfg.q_min_rad) q_cmd = cfg.q_min_rad;
        if (q_cmd > cfg.q_max_rad) q_cmd = cfg.q_max_rad;

        // PD impedance + feedforward torque
        float tau = kp * (q_cmd - q_meas) + kd * (dq_des - dq_meas) + tau_ff;

        // Hard limit virtual spring/damper guard if pushed beyond software stops
        static constexpr float WALL_KP = 40.0f;
        static constexpr float WALL_KD = 1.5f;
        if (q_meas < cfg.q_min_rad) {
            tau += WALL_KP * (cfg.q_min_rad - q_meas) - WALL_KD * dq_meas;
        } else if (q_meas > cfg.q_max_rad) {
            tau += WALL_KP * (cfg.q_max_rad - q_meas) - WALL_KD * dq_meas;
        }

        if (tau > MAX_JOINT_TORQUE_NM) tau = MAX_JOINT_TORQUE_NM;
        if (tau < -MAX_JOINT_TORQUE_NM) tau = -MAX_JOINT_TORQUE_NM;
        return tau;
    }

private:
    void updateLed(uint32_t now_ms) {
        switch (state_) {
            case SafetyState::DISARMED:
                digitalWrite(PIN_STATUS_LED, ((now_ms / 1000) % 2) == 0 ? HIGH : LOW);
                break;
            case SafetyState::ARMED:
                digitalWrite(PIN_STATUS_LED, HIGH);
                break;
            case SafetyState::SOFT_DAMPING:
                digitalWrite(PIN_STATUS_LED, ((now_ms / 150) % 2) == 0 ? HIGH : LOW);
                break;
            case SafetyState::LIMP_FAULT:
            case SafetyState::ESTOP:
                digitalWrite(PIN_STATUS_LED, ((now_ms / 60) % 2) == 0 ? HIGH : LOW);
                break;
        }
    }

    SafetyState state_ = SafetyState::DISARMED;
    uint32_t last_host_rx_ms_ = 0;
    uint32_t soft_damp_enter_ms_ = 0;
};
