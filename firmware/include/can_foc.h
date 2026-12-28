#pragma once

#include <Arduino.h>
#include <FlexCAN_T4.h>
#include <stdint.h>
#include "config.h"

// ============================================================================
// ODrive / MKS XDrive Mini CANSimple Protocol Definitions
// Arbitration ID = (node_id << 5) | cmd_id (11-bit standard CAN ID)
// ============================================================================
namespace CanSimple {

static constexpr uint8_t CMD_HEARTBEAT          = 0x001;
static constexpr uint8_t CMD_ESTOP              = 0x002;
static constexpr uint8_t CMD_SET_AXIS_STATE     = 0x007;
static constexpr uint8_t CMD_GET_ENCODER_EST    = 0x009;
static constexpr uint8_t CMD_SET_CTRL_MODE      = 0x00B;
static constexpr uint8_t CMD_SET_INPUT_POS      = 0x00C;
static constexpr uint8_t CMD_SET_INPUT_VEL      = 0x00D;
static constexpr uint8_t CMD_SET_INPUT_TORQUE   = 0x00E;
static constexpr uint8_t CMD_SET_LIMITS         = 0x00F;
static constexpr uint8_t CMD_GET_IQ             = 0x014;
static constexpr uint8_t CMD_GET_VBUS           = 0x017;
static constexpr uint8_t CMD_CLEAR_ERRORS       = 0x018;

// ODrive AxisState values
static constexpr uint32_t AXIS_STATE_IDLE                   = 1;
static constexpr uint32_t AXIS_STATE_FULL_CALIBRATION       = 3;
static constexpr uint32_t AXIS_STATE_MOTOR_CALIBRATION      = 4;
static constexpr uint32_t AXIS_STATE_ENCODER_OFFSET_CAL     = 7;
static constexpr uint32_t AXIS_STATE_CLOSED_LOOP_CONTROL    = 8;

// ODrive ControlMode values
static constexpr uint32_t CTRL_MODE_TORQUE   = 1;
static constexpr uint32_t CTRL_MODE_VELOCITY = 2;
static constexpr uint32_t CTRL_MODE_POSITION = 3;

// ODrive InputMode values
static constexpr uint32_t INPUT_MODE_PASSTHROUGH = 1;
static constexpr uint32_t INPUT_MODE_POS_FILTER  = 3;

inline uint32_t makeId(uint8_t node_id, uint8_t cmd_id) {
    return (static_cast<uint32_t>(node_id & 0x3F) << 5) | (cmd_id & 0x1F);
}

} // namespace CanSimple

struct ActuatorFeedback {
    float    pos_rad;            // Joint angle [rad]
    float    vel_rads;           // Joint angular velocity [rad/s]
    float    tau_est_nm;         // Estimated joint torque [Nm]
    float    motor_turns;        // Raw motor encoder turns
    float    motor_vel_turns_s;  // Raw motor velocity [turns/s]
    float    iq_measured_a;      // Measured q-axis current [A]
    float    vbus_v;             // Measured bus voltage [V]
    uint32_t axis_error;         // ODrive axis error bitfield
    uint8_t  axis_state;         // ODrive current axis state
    uint32_t last_hb_ms;         // Last heartbeat timestamp [ms]
    uint32_t last_enc_ms;        // Last encoder feedback timestamp [ms]
};

class CanFocBus {
public:
    CanFocBus();

    // Initialize CAN1 (front legs) and CAN2 (rear legs) at 1 Mbps.
    void begin();

    // Drain all pending RX frames from both CAN buses and update feedback state.
    void poll();

    // High-level actuator commands (joint_idx in 0..11)
    void setAxisState(uint8_t joint_idx, uint32_t state);
    void setControllerMode(uint8_t joint_idx, uint32_t ctrl_mode, uint32_t input_mode);
    void setLimits(uint8_t joint_idx, float vel_limit_turns_s, float current_limit_a);
    void clearErrors(uint8_t joint_idx);
    void sendEstop(uint8_t joint_idx);

    // Real-time setpoint commands (in joint space; handles gear ratio + sign + offset)
    void sendJointTorque(uint8_t joint_idx, float tau_joint_nm);
    void sendJointPos(uint8_t joint_idx, float q_rad, float dq_ff_rads, float tau_ff_nm);
    void sendJointVel(uint8_t joint_idx, float dq_rads, float tau_ff_nm);

    // Optional RTR polling if cyclic broadcast is not enabled on the MKS XDrive Mini
    void requestEncoderEstimate(uint8_t joint_idx);
    void requestIq(uint8_t joint_idx);
    void requestBusVoltage(uint8_t joint_idx);

    // Broadcast helpers over a bitmask of joints
    void enterClosedLoopAll(uint16_t mask, bool torque_mode = true);
    void enterIdleAll(uint16_t mask);
    void clearErrorsAll(uint16_t mask);
    void estopAll(uint16_t mask);

    // Zero calibration helper: sets current motor position as q_ref_rad
    void setZeroOffsetFromCurrent(uint8_t joint_idx, float q_ref_rad = 0.0f);

    // Read-only state access
    const ActuatorFeedback& feedback(uint8_t joint_idx) const { return fb_[joint_idx]; }
    uint16_t activeMask(uint32_t now_ms) const;
    uint16_t faultMask() const;
    float averageBusVoltage() const;

private:
    void writeFrame(CanBusId bus, uint32_t id, const uint8_t* data, uint8_t len, bool rtr = false);
    void handleFrame(const CAN_message_t& msg);
    int8_t findJointByNodeId(uint8_t node_id) const;

    FlexCAN_T4<CAN1, RX_SIZE_256, TX_SIZE_128> can1_;
    FlexCAN_T4<CAN2, RX_SIZE_256, TX_SIZE_128> can2_;

    ActuatorFeedback fb_[NUM_JOINTS];
    float            zero_turns_[NUM_JOINTS];
};
