#pragma once

#include <Arduino.h>
#include <stdint.h>

// ============================================================================
// Firmware Operating Modes
// ============================================================================
#define FW_MODE_SINGLE_ACTUATOR_TEST 1
#define FW_MODE_PHASE1_SINGLE_LEG    2
#define FW_MODE_FULL_12DOF_BRIDGE    3

#ifndef FW_MODE
#define FW_MODE FW_MODE_FULL_12DOF_BRIDGE
#endif

// ============================================================================
// Robot & Actuator Constants (Shared with software/quadruped/config.py)
// ============================================================================
static constexpr uint8_t NUM_LEGS            = 4;
static constexpr uint8_t JOINTS_PER_LEG      = 3;
static constexpr uint8_t NUM_JOINTS          = NUM_LEGS * JOINTS_PER_LEG;

static constexpr float GEAR_RATIO            = 9.0f;      // 9:1 planetary QDD
static constexpr float TWO_PI_F              = 6.28318530718f;
static constexpr float RAD_TO_MOTOR_TURNS    = GEAR_RATIO / TWO_PI_F;
static constexpr float MOTOR_TURNS_TO_RAD    = TWO_PI_F / GEAR_RATIO;

// Motor/QDD electrical & torque limits (5008 BLDC ~150 KV + MKS XDrive Mini)
static constexpr float MOTOR_KT_NM_PER_A     = 0.055f;    // Motor shaft Kt [Nm/A]
static constexpr float MAX_MOTOR_CURRENT_A   = 25.0f;     // Peak phase current [A]
static constexpr float MAX_MOTOR_VEL_TURNS_S = 35.0f;     // ~24.4 rad/s output
static constexpr float MAX_JOINT_TORQUE_NM   = 11.5f;     // Hard joint torque clamp [Nm]
static constexpr float SOFT_DAMPING_KD       = 0.80f;     // Passive damping [Nm*s/rad]
static constexpr float VBUS_MIN_V            = 19.5f;     // 6S LiPo low-voltage cutoff
static constexpr float VBUS_MAX_V            = 27.5f;     // Over-voltage fault threshold

// ============================================================================
// Control Loop & Watchdog Timings
// ============================================================================
static constexpr uint32_t CONTROL_LOOP_HZ        = 500;
static constexpr uint32_t CONTROL_PERIOD_US      = 1000000UL / CONTROL_LOOP_HZ;  // 2000 us
static constexpr uint32_t HOST_WATCHDOG_MS       = 100;   // Pi 5 packet timeout -> soft damping
static constexpr uint32_t SOFT_DAMPING_TO_LIMP_MS = 1500; // Time in soft damping before IDLE
static constexpr uint32_t CAN_HEARTBEAT_TIMEOUT_MS = 250; // Per-actuator CAN loss timeout

// ============================================================================
// Hardware Pins (Teensy 4.1)
// ============================================================================
// CAN1 (Front legs: FL 0..2, FR 3..5): TX1 = Pin 22, RX1 = Pin 23
// CAN2 (Rear legs:  RL 6..8, RR 9..11): TX2 = Pin 1,  RX2 = Pin 0
static constexpr uint32_t CAN_BAUDRATE       = 1000000;   // 1 Mbps
static constexpr uint8_t  PIN_ESTOP_IN       = 2;         // Normally-closed e-stop to GND (INPUT_PULLUP)
static constexpr uint8_t  PIN_STATUS_LED     = 13;        // Built-in Teensy 4.1 LED
static constexpr uint8_t  PIN_BUZZER         = 4;         // Optional piezo status indicator

// E-stop active polarity: NC switch opens -> pin pulled HIGH -> E-STOP ACTIVE.
// Set to false only on bench if using a normally-open pushbutton to GND.
static constexpr bool ESTOP_NC_LOGIC         = true;

// ============================================================================
// Joint Indexing, CAN Bus Mapping, Signs, and Soft Limits
// ============================================================================
// Joint index mapping:
//   0: FL_ABD   1: FL_HIP   2: FL_KNEE   (CAN1, Node IDs 0, 1, 2)
//   3: FR_ABD   4: FR_HIP   5: FR_KNEE   (CAN1, Node IDs 3, 4, 5)
//   6: RL_ABD   7: RL_HIP   8: RL_KNEE   (CAN2, Node IDs 6, 7, 8)
//   9: RR_ABD  10: RR_HIP  11: RR_KNEE   (CAN2, Node IDs 9, 10, 11)
enum CanBusId : uint8_t {
    BUS_CAN1_FRONT = 0,
    BUS_CAN2_REAR  = 1,
};

struct JointConfig {
    uint8_t  node_id;        // ODrive / MKS XDrive Mini CAN node ID (0..11)
    CanBusId bus;            // CAN1 (front) or CAN2 (rear)
    float    dir;            // +1.0f or -1.0f to match right-hand-rule joint sign
    float    zero_turns;     // Motor encoder offset at q=0 [turns] (calibrated per unit)
    float    q_min_rad;      // Software lower joint limit [rad]
    float    q_max_rad;      // Software upper joint limit [rad]
};

// Default symmetric mirror directions (verify on bench during Phase 1/4 bring-up)
static constexpr JointConfig JOINT_CFG[NUM_JOINTS] = {
    // Front-Left (CAN1)
    {  0, BUS_CAN1_FRONT,  1.0f, 0.0f, -0.65f,  0.65f }, // FL_ABD
    {  1, BUS_CAN1_FRONT,  1.0f, 0.0f, -1.20f,  2.20f }, // FL_HIP
    {  2, BUS_CAN1_FRONT,  1.0f, 0.0f, -2.65f, -0.45f }, // FL_KNEE
    // Front-Right (CAN1)
    {  3, BUS_CAN1_FRONT,  1.0f, 0.0f, -0.65f,  0.65f }, // FR_ABD
    {  4, BUS_CAN1_FRONT, -1.0f, 0.0f, -1.20f,  2.20f }, // FR_HIP
    {  5, BUS_CAN1_FRONT, -1.0f, 0.0f, -2.65f, -0.45f }, // FR_KNEE
    // Rear-Left (CAN2)
    {  6, BUS_CAN2_REAR,  -1.0f, 0.0f, -0.65f,  0.65f }, // RL_ABD
    {  7, BUS_CAN2_REAR,   1.0f, 0.0f, -1.20f,  2.20f }, // RL_HIP
    {  8, BUS_CAN2_REAR,   1.0f, 0.0f, -2.65f, -0.45f }, // RL_KNEE
    // Rear-Right (CAN2)
    {  9, BUS_CAN2_REAR,  -1.0f, 0.0f, -0.65f,  0.65f }, // RR_ABD
    { 10, BUS_CAN2_REAR,  -1.0f, 0.0f, -1.20f,  2.20f }, // RR_HIP
    { 11, BUS_CAN2_REAR,  -1.0f, 0.0f, -2.65f, -0.45f }, // RR_KNEE
};

// Active joint mask for each firmware mode
#if FW_MODE == FW_MODE_SINGLE_ACTUATOR_TEST
static constexpr uint16_t EXPECTED_JOINT_MASK = (1U << 0);
#elif FW_MODE == FW_MODE_PHASE1_SINGLE_LEG
static constexpr uint16_t EXPECTED_JOINT_MASK = (1U << 0) | (1U << 1) | (1U << 2);
#else
static constexpr uint16_t EXPECTED_JOINT_MASK = 0x0FFFU; // All 12 joints
#endif

// ============================================================================
// Binary Serial Bridge Protocol (Pi 5 <-> Teensy 4.1, COBS-framed + CRC16)
// ============================================================================
static constexpr uint8_t MSG_TYPE_CMD   = 0x01;
static constexpr uint8_t MSG_TYPE_STATE = 0x02;

// Command mode_flags bitmask
static constexpr uint8_t CMD_FLAG_ENABLE_MOTORS = (1U << 0);
static constexpr uint8_t CMD_FLAG_CLEAR_ERRORS  = (1U << 1);
static constexpr uint8_t CMD_FLAG_SOFT_DAMPING  = (1U << 2);
static constexpr uint8_t CMD_FLAG_SW_ESTOP      = (1U << 3);
static constexpr uint8_t CMD_FLAG_POS_MODE      = (1U << 4); // 0 = torque PD (default), 1 = native pos mode

struct __attribute__((packed)) JointCmdWire {
    float pos_rad;
    float vel_rads;
    float kp;
    float kd;
    float tau_ff;
};

struct __attribute__((packed)) HostCmdPacket {
    uint8_t      msg_type;            // MSG_TYPE_CMD (0x01)
    uint8_t      mode_flags;
    uint16_t     seq;
    JointCmdWire joints[NUM_JOINTS];  // 12 * 20 = 240 bytes
    uint16_t     crc16;               // CRC-16/CCITT-FALSE over preceding bytes
};

struct __attribute__((packed)) JointStateWire {
    float pos_rad;
    float vel_rads;
    float tau_est;
};

struct __attribute__((packed)) TelemetryPacket {
    uint8_t        msg_type;            // MSG_TYPE_STATE (0x02)
    uint8_t        safety_state;        // SafetyState enum
    uint16_t       seq_ack;
    uint32_t       timestamp_us;
    uint16_t       active_mask;         // Bitmask of actuators with live CAN heartbeat
    uint16_t       fault_mask;          // Bitmask of actuators reporting axis_error != 0
    float          bus_voltage;
    JointStateWire joints[NUM_JOINTS];  // 12 * 12 = 144 bytes
    uint16_t       crc16;               // CRC-16/CCITT-FALSE over preceding bytes
};

static_assert(sizeof(HostCmdPacket) == 246, "HostCmdPacket size mismatch");
static_assert(sizeof(TelemetryPacket) == 162, "TelemetryPacket size mismatch");
