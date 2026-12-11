# ☀️ SunPulse – Solar PV Performance Monitoring & Fault Detection System

## 1. Project Overview

SunPulse is an IoT-based solar photovoltaic (PV) monitoring system developed using the Raspberry Pi Pico W and MicroPython.

The system monitors solar panel voltage, current, power, light intensity, and temperature in real time. It uses predefined threshold values to identify abnormal operating conditions and provides alerts through an OLED display, LEDs, buzzer, and Telegram notifications.
## 📸 Project Gallery

### 🔧 Hardware Setup

<p align="center">
  <img src="images/Model_picture1.jpeg" width="48%" alt="SunPulse Hardware Setup 1">
  <img src="images/Model_picture2.jpeg" width="48%" alt="SunPulse Hardware Setup 2">
</p>

### ⚡ Solar Panel Performance Monitoring

**Normal Performance**

<p align="center">
  <img src="images/Normal_performance_oled_reading.jpeg" width="65%" alt="Normal Performance">
</p>

**Low Performance**

<p align="center">
  <img src="images/Low_performance_oled_reading.jpeg" width="65%" alt="Low Performance">
</p>

**Panel Disconnected**

<p align="center">
  <img src="images/pannel_disconnected_oled_reading.jpeg" width="65%" alt="Panel Disconnected">
</p>

### 📱 Telegram Notifications

<p align="center">
  <img src="images/Telegram_msg.jpeg" width="48%" alt="Telegram Notification 1">
  <img src="images/Telegram_msg%20(2).jpeg" width="48%" alt="Telegram Notification 2">
  <img src="images/Telegram_msg3.jpeg" width="48%" alt="Telegram Notification 3">
</p>


## 2. Objectives

- Monitor solar panel electrical parameters.
- Measure environmental light intensity.
- Monitor panel temperature.
- Detect panel disconnection and low-performance conditions.
- Provide real-time fault alerts.
- Enable remote monitoring through Telegram.

## 3. Hardware Components

| Component | Purpose |
|---|---|
| Raspberry Pi Pico W | Main microcontroller |
| INA219 | Voltage and shunt monitoring |
| BH1750 | Light intensity measurement |
| DS18B20 | Temperature measurement |
| SSD1306 OLED | Real-time data display |
| Green LED | Normal status indication |
| Red LED | Fault indication |
| Buzzer | Audible fault alert |
| Solar Panel | Renewable energy source |
| 220Ω Resistor | External load |

## 🔌 Circuit Diagram – Raspberry Pi Pico W

The following diagram illustrates the complete SunPulse hardware connections, including the Raspberry Pi Pico W, INA219, BH1750, DS18B20, OLED display, LEDs, buzzer and solar panel.

![SunPulse Pico W Wiring Diagram](images/SunPulse%20Pico%20W%20Wiring%20Diagram.png)

## 4. Pin Configuration

| Component | Pico W Pin |
|---|---|
| INA219 SDA | GP4 |
| INA219 SCL | GP5 |
| BH1750 SDA | GP4 |
| BH1750 SCL | GP5 |
| OLED SDA | GP4 |
| OLED SCL | GP5 |
| DS18B20 Data | GP16 |
| Green LED | GP14 |
| Red LED | GP15 |
| Buzzer | GP17 |

I2C devices share the same SDA and SCL connections.

## 5. Fault Detection Thresholds

| Parameter | Threshold | Status |
|---|---|---|
| Solar voltage | Below 0.90 V | Panel Disconnect |
| Solar voltage | 0.90 V to below 1.50 V | Low Performance |
| Solar voltage | 1.50 V or above | Normal / Light-based Status |
| Light intensity | 10 lux or below | Night |
| Light intensity | 100 lux or below | Low Light |
| Temperature | 50°C or above | High Temperature |
| Temperature | 60°C or above | Overheat |

**Note:** Panel disconnection and low-performance detection are based on voltage thresholds, not current or power thresholds.

## 6. System Features

- Real-time solar PV monitoring.
- Voltage-based fault detection.
- Environmental light monitoring.
- Temperature monitoring.
- OLED-based data visualization.
- LED and buzzer fault indication.
- Telegram notification support.
- Automatic Wi-Fi reconnection.
- Offline monitoring capability.

## 7. Software and Technologies

- MicroPython
- Raspberry Pi Pico W
- I2C Communication
- OneWire Communication
- Telegram Bot API
- Thonny IDE

## 8. Working Principle

1. The solar panel supplies electrical energy to the monitoring circuit.
2. INA219 monitors voltage and shunt voltage; current is estimated using the known external load resistance.
3. BH1750 measures surrounding light intensity.
4. DS18B20 measures temperature.
5. Raspberry Pi Pico W processes the sensor readings.
6. The system compares solar voltage and sensor readings against predefined thresholds.
7. OLED displays the monitoring data and system status.
8. LEDs and buzzer indicate fault conditions.
9. Telegram sends remote notifications when Wi-Fi is available.

## 9. Repository Structure

```text
SunPulse/
│
├── main.py
├── README.md
└── .gitignore
```

## 10. Future Enhancements

- Solar energy generation analysis.
- Historical performance data logging.
- Web-based monitoring dashboard.
- Solar panel efficiency analysis.
- Battery monitoring and integration.

## 11. Applications

- Small-scale solar PV systems.
- Educational renewable energy projects.
- Solar panel performance monitoring.
- IoT-based energy monitoring systems.

## 12. Author

**Sakti Sankar Lenka**

B.Tech – Computer Science and Engineering (IoT)

SOA University, ITER

---

**Project:** SunPulse – Solar PV Performance Monitoring and Fault Detection System
