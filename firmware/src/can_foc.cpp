#include "can_foc.h"
#include <string.h>

namespace {

inline void packFloatLE(uint8_t* dst, float val) {
    memcpy(dst, &val, sizeof(float));
}

inline void packU32LE(uint8_t* dst, uint32_t val) {
    memcpy(dst, &val, sizeof(uint32_t));
}

inline void packI16LE(uint8_t* dst, int16_t val) {
    memcpy(dst, &val, sizeof(int16_t));
}

inline float unpackFloatLE(const uint8_t* src) {
    float val = 0.0f;
    memcpy(&val, src, sizeof(float));
    return val;
}

inline uint32_t unpackU32LE(const uint8_t* src) {
    uint32_t val = 0;
    memcpy(&val, src, sizeof(uint32_t));
    return val;
}

inline float clampf(float x, float lo, float hi) {
    if (x < lo) return lo;
    if (x > hi) return hi;
    return x;
}

} // namespace

CanFocBus::CanFocBus() {
    memset(fb_, 0, sizeof(fb_));
    for (uint8_t i = 0; i < NUM_JOINTS; ++i) {
        zero_turns_[i] = JOINT_CFG[i].zero_turns;
    }
}

void CanFocBus::begin() {
    // CAN1: Front legs (FL 0..2, FR 3..5) on Teensy 4.1 pins 22 (TX1) / 23 (RX1)
    can1_.begin();
    can1_.setBaudRate(CAN_BAUDRATE);
    can1_.setMaxMB(16);
    can1_.enableFIFO();

    // CAN2: Rear legs (RL 6..8, RR 9..11) on Teensy 4.1 pins 1 (TX2) / 0 (RX2)
    can2_.begin();
    can2_.setBaudRate(CAN_BAUDRATE);
    can2_.setMaxMB(16);
    can2_.enableFIFO();
}

void CanFocBus::poll() {
    CAN_message_t msg;
    while (can1_.read(msg)) {
        handleFrame(msg);
    }
    while (can2_.read(msg)) {
        handleFrame(msg);
    }
}

int8_t CanFocBus::findJointByNodeId(uint8_t node_id) const {
    for (uint8_t i = 0; i < NUM_JOINTS; ++i) {
        if (JOINT_CFG[i].node_id == node_id) {
            return static_cast<int8_t>(i);
        }
    }
    return -1;
}

void CanFocBus::handleFrame(const CAN_message_t& msg) {
    if (msg.flags.extended) {
        return; // CANSimple uses standard 11-bit frames only
    }

    const uint8_t node_id = static_cast<uint8_t>((msg.id >> 5) & 0x3F);
    const uint8_t cmd_id  = static_cast<uint8_t>(msg.id & 0x1F);

    const int8_t idx = findJointByNodeId(node_id);
    if (idx < 0) {
        return;
    }

    ActuatorFeedback& fb = fb_[idx];
    const JointConfig& cfg = JOINT_CFG[idx];
    const uint32_t now_ms = millis();

    switch (cmd_id) {
        case CanSimple::CMD_HEARTBEAT:
            if (msg.len >= 5) {
                fb.axis_error = unpackU32LE(&msg.buf[0]);
                fb.axis_state = msg.buf[4];
                fb.last_hb_ms = now_ms;
            }
            break;

        case CanSimple::CMD_GET_ENCODER_EST:
            if (msg.len >= 8) {
                fb.motor_turns       = unpackFloatLE(&msg.buf[0]);
                fb.motor_vel_turns_s = unpackFloatLE(&msg.buf[4]);
                fb.pos_rad           = cfg.dir * (fb.motor_turns - zero_turns_[idx]) * MOTOR_TURNS_TO_RAD;
                fb.vel_rads          = cfg.dir * fb.motor_vel_turns_s * MOTOR_TURNS_TO_RAD;
                fb.last_enc_ms       = now_ms;
            }
            break;

        case CanSimple::CMD_GET_IQ:
            if (msg.len >= 8) {
                fb.iq_measured_a = unpackFloatLE(&msg.buf[4]);
                fb.tau_est_nm    = cfg.dir * fb.iq_measured_a * MOTOR_KT_NM_PER_A * GEAR_RATIO;
            }
            break;

        case CanSimple::CMD_GET_VBUS:
            if (msg.len >= 4) {
                fb.vbus_v = unpackFloatLE(&msg.buf[0]);
            }
            break;

        default:
            break;
    }
}

void CanFocBus::writeFrame(CanBusId bus, uint32_t id, const uint8_t* data, uint8_t len, bool rtr) {
    CAN_message_t msg;
    msg.id = id;
    msg.len = len;
    msg.flags.extended = 0;
    msg.flags.remote = rtr ? 1 : 0;
    if (!rtr && data != nullptr && len > 0) {
        memcpy(msg.buf, data, len);
    }

    if (bus == BUS_CAN1_FRONT) {
        can1_.write(msg);
    } else {
        can2_.write(msg);
    }
}

void CanFocBus::setAxisState(uint8_t joint_idx, uint32_t state) {
    if (joint_idx >= NUM_JOINTS) return;
    uint8_t buf[4];
    packU32LE(buf, state);
    const JointConfig& cfg = JOINT_CFG[joint_idx];
    writeFrame(cfg.bus, CanSimple::makeId(cfg.node_id, CanSimple::CMD_SET_AXIS_STATE), buf, 4);
}

void CanFocBus::setControllerMode(uint8_t joint_idx, uint32_t ctrl_mode, uint32_t input_mode) {
    if (joint_idx >= NUM_JOINTS) return;
    uint8_t buf[8];
    packU32LE(&buf[0], ctrl_mode);
    packU32LE(&buf[4], input_mode);
    const JointConfig& cfg = JOINT_CFG[joint_idx];
    writeFrame(cfg.bus, CanSimple::makeId(cfg.node_id, CanSimple::CMD_SET_CTRL_MODE), buf, 8);
}

void CanFocBus::setLimits(uint8_t joint_idx, float vel_limit_turns_s, float current_limit_a) {
    if (joint_idx >= NUM_JOINTS) return;
    uint8_t buf[8];
    packFloatLE(&buf[0], vel_limit_turns_s);
    packFloatLE(&buf[4], current_limit_a);
    const JointConfig& cfg = JOINT_CFG[joint_idx];
    writeFrame(cfg.bus, CanSimple::makeId(cfg.node_id, CanSimple::CMD_SET_LIMITS), buf, 8);
}

void CanFocBus::clearErrors(uint8_t joint_idx) {
    if (joint_idx >= NUM_JOINTS) return;
    const JointConfig& cfg = JOINT_CFG[joint_idx];
    writeFrame(cfg.bus, CanSimple::makeId(cfg.node_id, CanSimple::CMD_CLEAR_ERRORS), nullptr, 0);
}

void CanFocBus::sendEstop(uint8_t joint_idx) {
    if (joint_idx >= NUM_JOINTS) return;
    const JointConfig& cfg = JOINT_CFG[joint_idx];
    writeFrame(cfg.bus, CanSimple::makeId(cfg.node_id, CanSimple::CMD_ESTOP), nullptr, 0);
}

void CanFocBus::sendJointTorque(uint8_t joint_idx, float tau_joint_nm) {
    if (joint_idx >= NUM_JOINTS) return;
    const JointConfig& cfg = JOINT_CFG[joint_idx];
    const float clamped = clampf(tau_joint_nm, -MAX_JOINT_TORQUE_NM, MAX_JOINT_TORQUE_NM);
    const float tau_motor = cfg.dir * (clamped / GEAR_RATIO);

    uint8_t buf[4];
    packFloatLE(buf, tau_motor);
    writeFrame(cfg.bus, CanSimple::makeId(cfg.node_id, CanSimple::CMD_SET_INPUT_TORQUE), buf, 4);
}

void CanFocBus::sendJointPos(uint8_t joint_idx, float q_rad, float dq_ff_rads, float tau_ff_nm) {
    if (joint_idx >= NUM_JOINTS) return;
    const JointConfig& cfg = JOINT_CFG[joint_idx];
    const float q_clamped = clampf(q_rad, cfg.q_min_rad, cfg.q_max_rad);
    const float tau_clamped = clampf(tau_ff_nm, -MAX_JOINT_TORQUE_NM, MAX_JOINT_TORQUE_NM);

    const float pos_turns = zero_turns_[joint_idx] + cfg.dir * q_clamped * RAD_TO_MOTOR_TURNS;
    const float vel_turns_s = cfg.dir * dq_ff_rads * RAD_TO_MOTOR_TURNS;
    const float tau_motor_nm = cfg.dir * (tau_clamped / GEAR_RATIO);

    // CANSimple Set_Input_Pos: float32 pos, int16 vel_ff (0.001 turns/s), int16 torque_ff (0.001 Nm)
    const int16_t vel_i16 = static_cast<int16_t>(clampf(vel_turns_s * 1000.0f, -32767.0f, 32767.0f));
    const int16_t tau_i16 = static_cast<int16_t>(clampf(tau_motor_nm * 1000.0f, -32767.0f, 32767.0f));

    uint8_t buf[8];
    packFloatLE(&buf[0], pos_turns);
    packI16LE(&buf[4], vel_i16);
    packI16LE(&buf[6], tau_i16);
    writeFrame(cfg.bus, CanSimple::makeId(cfg.node_id, CanSimple::CMD_SET_INPUT_POS), buf, 8);
}

void CanFocBus::sendJointVel(uint8_t joint_idx, float dq_rads, float tau_ff_nm) {
    if (joint_idx >= NUM_JOINTS) return;
    const JointConfig& cfg = JOINT_CFG[joint_idx];
    const float vel_turns_s = cfg.dir * dq_rads * RAD_TO_MOTOR_TURNS;
    const float tau_motor_nm = cfg.dir * (clampf(tau_ff_nm, -MAX_JOINT_TORQUE_NM, MAX_JOINT_TORQUE_NM) / GEAR_RATIO);

    uint8_t buf[8];
    packFloatLE(&buf[0], vel_turns_s);
    packFloatLE(&buf[4], tau_motor_nm);
    writeFrame(cfg.bus, CanSimple::makeId(cfg.node_id, CanSimple::CMD_SET_INPUT_VEL), buf, 8);
}

void CanFocBus::requestEncoderEstimate(uint8_t joint_idx) {
    if (joint_idx >= NUM_JOINTS) return;
    const JointConfig& cfg = JOINT_CFG[joint_idx];
    writeFrame(cfg.bus, CanSimple::makeId(cfg.node_id, CanSimple::CMD_GET_ENCODER_EST), nullptr, 0, true);
}

void CanFocBus::requestIq(uint8_t joint_idx) {
    if (joint_idx >= NUM_JOINTS) return;
    const JointConfig& cfg = JOINT_CFG[joint_idx];
    writeFrame(cfg.bus, CanSimple::makeId(cfg.node_id, CanSimple::CMD_GET_IQ), nullptr, 0, true);
}

void CanFocBus::requestBusVoltage(uint8_t joint_idx) {
    if (joint_idx >= NUM_JOINTS) return;
    const JointConfig& cfg = JOINT_CFG[joint_idx];
    writeFrame(cfg.bus, CanSimple::makeId(cfg.node_id, CanSimple::CMD_GET_VBUS), nullptr, 0, true);
}

void CanFocBus::enterClosedLoopAll(uint16_t mask, bool torque_mode) {
    const uint32_t ctrl = torque_mode ? CanSimple::CTRL_MODE_TORQUE : CanSimple::CTRL_MODE_POSITION;
    for (uint8_t i = 0; i < NUM_JOINTS; ++i) {
        if (!(mask & (1U << i))) continue;
        setLimits(i, MAX_MOTOR_VEL_TURNS_S, MAX_MOTOR_CURRENT_A);
        setControllerMode(i, ctrl, CanSimple::INPUT_MODE_PASSTHROUGH);
        setAxisState(i, CanSimple::AXIS_STATE_CLOSED_LOOP_CONTROL);
    }
}

void CanFocBus::enterIdleAll(uint16_t mask) {
    for (uint8_t i = 0; i < NUM_JOINTS; ++i) {
        if (!(mask & (1U << i))) continue;
        sendJointTorque(i, 0.0f);
        setAxisState(i, CanSimple::AXIS_STATE_IDLE);
    }
}

void CanFocBus::clearErrorsAll(uint16_t mask) {
    for (uint8_t i = 0; i < NUM_JOINTS; ++i) {
        if (!(mask & (1U << i))) continue;
        clearErrors(i);
    }
}

void CanFocBus::estopAll(uint16_t mask) {
    for (uint8_t i = 0; i < NUM_JOINTS; ++i) {
        if (!(mask & (1U << i))) continue;
        sendEstop(i);
    }
}

void CanFocBus::setZeroOffsetFromCurrent(uint8_t joint_idx, float q_ref_rad) {
    if (joint_idx >= NUM_JOINTS) return;
    const JointConfig& cfg = JOINT_CFG[joint_idx];
    zero_turns_[joint_idx] = fb_[joint_idx].motor_turns - cfg.dir * q_ref_rad * RAD_TO_MOTOR_TURNS;
}

uint16_t CanFocBus::activeMask(uint32_t now_ms) const {
    uint16_t mask = 0;
    for (uint8_t i = 0; i < NUM_JOINTS; ++i) {
        if (fb_[i].last_hb_ms != 0 && (now_ms - fb_[i].last_hb_ms) <= CAN_HEARTBEAT_TIMEOUT_MS) {
            mask |= (1U << i);
        }
    }
    return mask;
}

uint16_t CanFocBus::faultMask() const {
    uint16_t mask = 0;
    for (uint8_t i = 0; i < NUM_JOINTS; ++i) {
        if (fb_[i].axis_error != 0) {
            mask |= (1U << i);
        }
    }
    return mask;
}

float CanFocBus::averageBusVoltage() const {
    float sum = 0.0f;
    uint8_t count = 0;
    for (uint8_t i = 0; i < NUM_JOINTS; ++i) {
        if (fb_[i].vbus_v > 5.0f) {
            sum += fb_[i].vbus_v;
            ++count;
        }
    }
    return (count > 0) ? (sum / static_cast<float>(count)) : 0.0f;
}
