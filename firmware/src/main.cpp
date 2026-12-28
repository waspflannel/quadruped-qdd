#include <Arduino.h>
#include <math.h>
#include <string.h>

#include "config.h"
#include "can_foc.h"
#include "safety.h"

namespace {

CanFocBus        g_can;
SafetySupervisor g_safety;

// ============================================================================
// CRC-16/CCITT-FALSE & COBS Framing (Matches software/quadruped/bridge.py)
// ============================================================================
uint16_t crc16Ccitt(const uint8_t* data, size_t len) {
    uint16_t crc = 0xFFFF;
    for (size_t i = 0; i < len; ++i) {
        crc ^= static_cast<uint16_t>(data[i]) << 8;
        for (uint8_t b = 0; b < 8; ++b) {
            if (crc & 0x8000) {
                crc = static_cast<uint16_t>((crc << 1) ^ 0x1021);
            } else {
                crc = static_cast<uint16_t>(crc << 1);
            }
        }
    }
    return crc;
}

size_t cobsEncode(const uint8_t* input, size_t len, uint8_t* output) {
    size_t read_idx  = 0;
    size_t write_idx = 1;
    size_t code_idx  = 0;
    uint8_t code     = 1;

    while (read_idx < len) {
        if (input[read_idx] == 0) {
            output[code_idx] = code;
            code = 1;
            code_idx = write_idx++;
            read_idx++;
        } else {
            output[write_idx++] = input[read_idx++];
            code++;
            if (code == 0xFF) {
                output[code_idx] = code;
                code = 1;
                code_idx = write_idx++;
            }
        }
    }
    output[code_idx] = code;
    return write_idx;
}

size_t cobsDecode(const uint8_t* input, size_t len, uint8_t* output, size_t max_out) {
    size_t read_idx  = 0;
    size_t write_idx = 0;

    while (read_idx < len) {
        const uint8_t code = input[read_idx];
        if (code == 0 || (read_idx + code) > (len + 1)) {
            return 0; // Malformed frame
        }
        read_idx++;
        for (uint8_t i = 1; i < code; ++i) {
            if (write_idx >= max_out) return 0;
            output[write_idx++] = input[read_idx++];
        }
        if (code < 0xFF && read_idx < len) {
            if (write_idx >= max_out) return 0;
            output[write_idx++] = 0;
        }
    }
    return write_idx;
}

// ============================================================================
// Mode 1: SINGLE_ACTUATOR_TEST (Node 0 sine-wave bench test + ASCII CLI)
// ============================================================================
#if FW_MODE == FW_MODE_SINGLE_ACTUATOR_TEST

bool     g_test_enabled = false;
uint32_t g_test_start_ms = 0;

void runSingleActuatorTestTick(uint32_t now_ms, uint32_t tick_count) {
    // Simple interactive USB Serial CLI:
    //   'e' = arm & run sine wave, 's' = soft stop, 'z' = zero current pos, 'c' = clear errors
    while (Serial.available() > 0) {
        const char ch = static_cast<char>(Serial.read());
        if (ch == 'e' || ch == 'E') {
            g_can.clearErrorsAll(EXPECTED_JOINT_MASK);
            g_can.enterClosedLoopAll(EXPECTED_JOINT_MASK, true);
            g_test_enabled = true;
            g_test_start_ms = now_ms;
            Serial.println("[TEST] Armed node 0 (0.5 rad @ 0.5 Hz sine)");
        } else if (ch == 's' || ch == 'S' || ch == ' ') {
            g_test_enabled = false;
            g_can.enterIdleAll(EXPECTED_JOINT_MASK);
            Serial.println("[TEST] Disarmed node 0 -> IDLE");
        } else if (ch == 'z' || ch == 'Z') {
            g_can.setZeroOffsetFromCurrent(0, 0.0f);
            Serial.println("[TEST] Zeroed node 0 at current position");
        } else if (ch == 'c' || ch == 'C') {
            g_can.clearErrorsAll(EXPECTED_JOINT_MASK);
            Serial.println("[TEST] Cleared errors on node 0");
        }
    }

    const uint16_t active = g_can.activeMask(now_ms);
    const uint16_t faults = g_can.faultMask();
    const bool transitioned = g_safety.update(
        now_ms, g_test_enabled, false, false, false,
        active, faults, g_can.averageBusVoltage(), false
    );

    if (transitioned && g_safety.state() == SafetyState::ESTOP) {
        g_can.estopAll(EXPECTED_JOINT_MASK);
        g_test_enabled = false;
    }

    const ActuatorFeedback& fb = g_can.feedback(0);
    if (g_safety.state() == SafetyState::ARMED && g_test_enabled) {
        const float t = static_cast<float>(now_ms - g_test_start_ms) * 0.001f;
        const float q_des  = 0.50f * sinf(TWO_PI_F * 0.5f * t);
        const float dq_des = 0.50f * TWO_PI_F * 0.5f * cosf(TWO_PI_F * 0.5f * t);
        const float tau = SafetySupervisor::computeSafeJointTorque(
            0, q_des, dq_des, 12.0f, 0.6f, 0.0f, fb.pos_rad, fb.vel_rads
        );
        g_can.sendJointTorque(0, tau);
    } else if (g_safety.state() == SafetyState::SOFT_DAMPING) {
        g_can.sendJointTorque(0, -SOFT_DAMPING_KD * fb.vel_rads);
    } else if (transitioned) {
        g_can.enterIdleAll(EXPECTED_JOINT_MASK);
    }

    // 10 Hz status print
    if ((tick_count % 50) == 0) {
        Serial.printf("state=%u q=%.3f rad dq=%.2f rad/s tau=%.2f Nm vbus=%.1fV err=0x%lx\n",
                      g_safety.stateCode(), fb.pos_rad, fb.vel_rads, fb.tau_est_nm,
                      fb.vbus_v, static_cast<unsigned long>(fb.axis_error));
    }
}

// ============================================================================
// Mode 2: PHASE1_SINGLE_LEG (Front-Left 3-DOF leg stand/squat bench test)
// ============================================================================
#elif FW_MODE == FW_MODE_PHASE1_SINGLE_LEG

bool     g_leg_enabled = false;
uint32_t g_leg_start_ms = 0;

void runPhase1SingleLegTick(uint32_t now_ms, uint32_t tick_count) {
    // Bench CLI for 3-DOF FL leg (Nodes 0, 1, 2 on CAN1):
    //   'e' = arm & gentle squat cycle, 's' = soft stop, 'z' = zero pose, 'c' = clear errors
    while (Serial.available() > 0) {
        const char ch = static_cast<char>(Serial.read());
        if (ch == 'e' || ch == 'E') {
            g_can.clearErrorsAll(EXPECTED_JOINT_MASK);
            g_can.enterClosedLoopAll(EXPECTED_JOINT_MASK, true);
            g_leg_enabled = true;
            g_leg_start_ms = now_ms;
            Serial.println("[LEG] Armed FL leg (nodes 0,1,2) -> gentle squat trajectory");
        } else if (ch == 's' || ch == 'S' || ch == ' ') {
            g_leg_enabled = false;
            Serial.println("[LEG] Soft-damping FL leg -> IDLE");
        } else if (ch == 'z' || ch == 'Z') {
            // Calibrate at crouched calibration jig pose: abd=0, hip=+0.70 rad, knee=-1.40 rad
            g_can.setZeroOffsetFromCurrent(0,  0.00f);
            g_can.setZeroOffsetFromCurrent(1,  0.70f);
            g_can.setZeroOffsetFromCurrent(2, -1.40f);
            Serial.println("[LEG] Zeroed FL leg at reference pose (0.0, +0.70, -1.40 rad)");
        } else if (ch == 'c' || ch == 'C') {
            g_can.clearErrorsAll(EXPECTED_JOINT_MASK);
            Serial.println("[LEG] Cleared errors on FL leg");
        }
    }

    const uint16_t active = g_can.activeMask(now_ms);
    const uint16_t faults = g_can.faultMask();
    const bool transitioned = g_safety.update(
        now_ms, g_leg_enabled, false, false, false,
        active, faults, g_can.averageBusVoltage(), false
    );

    if (transitioned && g_safety.state() == SafetyState::ESTOP) {
        g_can.estopAll(EXPECTED_JOINT_MASK);
        g_leg_enabled = false;
    }

    if (g_safety.state() == SafetyState::ARMED && g_leg_enabled) {
        const float t = static_cast<float>(now_ms - g_leg_start_ms) * 0.001f;
        const float s = 0.5f * (1.0f - cosf(TWO_PI_F * 0.4f * t)); // 0..1 smooth squat
        const float q_des[3] = {
            0.0f,
            0.60f + 0.30f * s,       // Hip: 0.60 -> 0.90 rad
            -1.20f - 0.60f * s       // Knee: -1.20 -> -1.80 rad
        };
        const float kp[3] = { 18.0f, 20.0f, 20.0f };
        const float kd[3] = {  0.8f,  0.9f,  0.9f };

        for (uint8_t j = 0; j < 3; ++j) {
            const ActuatorFeedback& fb = g_can.feedback(j);
            const float tau = SafetySupervisor::computeSafeJointTorque(
                j, q_des[j], 0.0f, kp[j], kd[j], 0.0f, fb.pos_rad, fb.vel_rads
            );
            g_can.sendJointTorque(j, tau);
        }
    } else if (g_safety.state() == SafetyState::SOFT_DAMPING) {
        for (uint8_t j = 0; j < 3; ++j) {
            g_can.sendJointTorque(j, -SOFT_DAMPING_KD * g_can.feedback(j).vel_rads);
        }
    } else if (transitioned) {
        g_can.enterIdleAll(EXPECTED_JOINT_MASK);
    }

    if ((tick_count % 50) == 0) {
        Serial.printf("state=%u active=0x%03X q=[%.2f, %.2f, %.2f] vbus=%.1fV\n",
                      g_safety.stateCode(), active,
                      g_can.feedback(0).pos_rad,
                      g_can.feedback(1).pos_rad,
                      g_can.feedback(2).pos_rad,
                      g_can.averageBusVoltage());
    }
}

// ============================================================================
// Mode 3: FULL_12DOF_BRIDGE (500 Hz COBS Binary Bridge with Raspberry Pi 5)
// ============================================================================
#else

uint8_t       g_rx_cobs_buf[512];
size_t        g_rx_cobs_len = 0;
HostCmdPacket g_last_cmd;
bool          g_has_cmd = false;
bool          g_motors_closed_loop = false;
bool          g_last_pos_mode = false;

void pollHostSerial(uint32_t now_ms) {
    while (Serial.available() > 0) {
        const uint8_t b = static_cast<uint8_t>(Serial.read());
        if (b == 0x00) {
            if (g_rx_cobs_len > 0) {
                uint8_t decoded[sizeof(HostCmdPacket) + 8];
                const size_t dec_len = cobsDecode(g_rx_cobs_buf, g_rx_cobs_len, decoded, sizeof(decoded));
                if (dec_len == sizeof(HostCmdPacket)) {
                    HostCmdPacket candidate;
                    memcpy(&candidate, decoded, sizeof(HostCmdPacket));
                    const uint16_t rx_crc = candidate.crc16;
                    const uint16_t calc_crc = crc16Ccitt(decoded, sizeof(HostCmdPacket) - sizeof(uint16_t));
                    if (candidate.msg_type == MSG_TYPE_CMD && rx_crc == calc_crc) {
                        g_last_cmd = candidate;
                        g_has_cmd = true;
                        g_safety.feedHostWatchdog(now_ms);
                    }
                }
                g_rx_cobs_len = 0;
            }
        } else {
            if (g_rx_cobs_len < sizeof(g_rx_cobs_buf)) {
                g_rx_cobs_buf[g_rx_cobs_len++] = b;
            } else {
                g_rx_cobs_len = 0; // Overflow -> discard frame until next delimiter
            }
        }
    }
}

void sendTelemetryPacket(uint32_t now_ms) {
    TelemetryPacket pkt;
    pkt.msg_type     = MSG_TYPE_STATE;
    pkt.safety_state = g_safety.stateCode();
    pkt.seq_ack      = g_has_cmd ? g_last_cmd.seq : 0;
    pkt.timestamp_us = micros();
    pkt.active_mask  = g_can.activeMask(now_ms);
    pkt.fault_mask   = g_can.faultMask();
    pkt.bus_voltage  = g_can.averageBusVoltage();

    for (uint8_t i = 0; i < NUM_JOINTS; ++i) {
        const ActuatorFeedback& fb = g_can.feedback(i);
        pkt.joints[i].pos_rad  = fb.pos_rad;
        pkt.joints[i].vel_rads = fb.vel_rads;
        pkt.joints[i].tau_est  = fb.tau_est_nm;
    }

    pkt.crc16 = crc16Ccitt(reinterpret_cast<const uint8_t*>(&pkt), sizeof(TelemetryPacket) - sizeof(uint16_t));

    uint8_t encoded[sizeof(TelemetryPacket) + 16];
    const size_t enc_len = cobsEncode(reinterpret_cast<const uint8_t*>(&pkt), sizeof(TelemetryPacket), encoded);
    encoded[enc_len] = 0x00; // Frame delimiter
    Serial.write(encoded, enc_len + 1);
}

void runFullBridgeTick(uint32_t now_ms) {
    pollHostSerial(now_ms);

    const bool req_enable    = g_has_cmd && ((g_last_cmd.mode_flags & CMD_FLAG_ENABLE_MOTORS) != 0);
    const bool req_clear     = g_has_cmd && ((g_last_cmd.mode_flags & CMD_FLAG_CLEAR_ERRORS) != 0);
    const bool req_soft_damp = g_has_cmd && ((g_last_cmd.mode_flags & CMD_FLAG_SOFT_DAMPING) != 0);
    const bool req_sw_estop  = g_has_cmd && ((g_last_cmd.mode_flags & CMD_FLAG_SW_ESTOP) != 0);
    const bool req_pos_mode  = g_has_cmd && ((g_last_cmd.mode_flags & CMD_FLAG_POS_MODE) != 0);

    if (req_clear) {
        g_can.clearErrorsAll(EXPECTED_JOINT_MASK);
    }

    const uint16_t active = g_can.activeMask(now_ms);
    const uint16_t faults = g_can.faultMask();
    const bool transitioned = g_safety.update(
        now_ms, req_enable, req_soft_damp, req_sw_estop, req_clear,
        active, faults, g_can.averageBusVoltage(), true
    );

    const SafetyState st = g_safety.state();
    if (st == SafetyState::ESTOP) {
        if (transitioned) {
            g_can.estopAll(EXPECTED_JOINT_MASK);
            g_motors_closed_loop = false;
        }
    } else if (st == SafetyState::ARMED) {
        if (!g_motors_closed_loop || (req_pos_mode != g_last_pos_mode)) {
            g_can.enterClosedLoopAll(EXPECTED_JOINT_MASK, !req_pos_mode);
            g_motors_closed_loop = true;
            g_last_pos_mode = req_pos_mode;
        }
        for (uint8_t i = 0; i < NUM_JOINTS; ++i) {
            const JointCmdWire& cmd = g_last_cmd.joints[i];
            const ActuatorFeedback& fb = g_can.feedback(i);
            if (req_pos_mode) {
                g_can.sendJointPos(i, cmd.pos_rad, cmd.vel_rads, cmd.tau_ff);
            } else {
                const float tau = SafetySupervisor::computeSafeJointTorque(
                    i, cmd.pos_rad, cmd.vel_rads, cmd.kp, cmd.kd, cmd.tau_ff,
                    fb.pos_rad, fb.vel_rads
                );
                g_can.sendJointTorque(i, tau);
            }
        }
    } else if (st == SafetyState::SOFT_DAMPING) {
        // Ensure torque control so passive viscous damping works even if we were in pos mode
        if (transitioned && g_last_pos_mode) {
            g_can.enterClosedLoopAll(EXPECTED_JOINT_MASK, true);
            g_last_pos_mode = false;
        }
        for (uint8_t i = 0; i < NUM_JOINTS; ++i) {
            g_can.sendJointTorque(i, -SOFT_DAMPING_KD * g_can.feedback(i).vel_rads);
        }
    } else {
        // DISARMED or LIMP_FAULT -> keep actuators safely IDLE
        if (transitioned || g_motors_closed_loop) {
            g_can.enterIdleAll(EXPECTED_JOINT_MASK);
            g_motors_closed_loop = false;
        }
    }

    sendTelemetryPacket(now_ms);
}

#endif // FW_MODE

uint32_t g_next_tick_us = 0;
uint32_t g_tick_count   = 0;

} // namespace

void setup() {
    Serial.begin(115200); // Teensy 4.1 USB CDC ignores baud and runs at full USB High-Speed
    g_safety.begin();
    g_can.begin();

    delay(100);
    g_can.enterIdleAll(EXPECTED_JOINT_MASK);
    g_next_tick_us = micros();

#if FW_MODE == FW_MODE_SINGLE_ACTUATOR_TEST
    Serial.println("=== Quadruped QDD: SINGLE_ACTUATOR_TEST (Node 0 on CAN1) ===");
    Serial.println("Keys: [e]=arm sine, [s]=stop, [z]=zero, [c]=clear errors");
#elif FW_MODE == FW_MODE_PHASE1_SINGLE_LEG
    Serial.println("=== Quadruped QDD: PHASE1_SINGLE_LEG (FL Nodes 0,1,2 on CAN1) ===");
    Serial.println("Keys: [e]=arm squat, [s]=stop, [z]=zero ref pose, [c]=clear errors");
#endif
}

void loop() {
    // Continuously drain CAN RX FIFOs between ticks
    g_can.poll();

    const uint32_t now_us = micros();
    if (static_cast<int32_t>(now_us - g_next_tick_us) < 0) {
        return;
    }
    g_next_tick_us += CONTROL_PERIOD_US;
    // Recover cleanly if a tick overran
    if (static_cast<int32_t>(now_us - g_next_tick_us) > static_cast<int32_t>(CONTROL_PERIOD_US * 2)) {
        g_next_tick_us = now_us + CONTROL_PERIOD_US;
    }

    const uint32_t now_ms = millis();

    // Poll bus voltage from node 0 at 10 Hz (and optional encoder RTR if cyclic TX is disabled)
    if ((g_tick_count % 50) == 0) {
        g_can.requestBusVoltage(0);
    }

#if FW_MODE == FW_MODE_SINGLE_ACTUATOR_TEST
    runSingleActuatorTestTick(now_ms, g_tick_count);
#elif FW_MODE == FW_MODE_PHASE1_SINGLE_LEG
    runPhase1SingleLegTick(now_ms, g_tick_count);
#else
    runFullBridgeTick(now_ms);
#endif

    ++g_tick_count;
}
