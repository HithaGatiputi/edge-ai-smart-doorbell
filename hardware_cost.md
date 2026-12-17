# Team 22 ESP32 cost and energy

Both models use 8-bit QAT, SRAM placement, and SIMD.
Gesture threshold: 0.95. Gesture cooldown: 2.5 s.
With both models loaded, INFO reported 235,856 bytes of free SRAM.
Benchmark starting free SRAM: 320,544 bytes.

## Warm inference benchmark
| Model | Flash + C | SRAM + SIMD | Speedup |
|---|---:|---:|---:|
| word | 4317.0 µs | 686.6 µs | 6.3× |
| gesture | 4049.5 µs | 618.4 µs | 6.5× |

## Memory
Word weights and biases: 43,416 B. Gesture weights and biases: 41,048 B.
Together they occupy 84,464 B before SRAM allocation overhead.
The float32 input windows use 2,548 B (word) and 2,400 B (gesture).
Runtime also uses scales, shared activation buffers, and streaming buffers.

## Day 1

Source: `run_22_sram_simd.json`

| Stage | Total time | Share of scene |
|---|---:|---:|
| MFCC | 26.691 s | 8.90% |
| Word model | 1.039 s | 0.35% |
| Gesture model | 0.954 s | 0.32% |
| Detection and door rules | 0.004 s | 0.00% |
| Sending results | 0.003 s | 0.00% |
| Framing, CRC, and buffers | 35.069 s | 11.69% |
| Total busy | 63.759 s | 21.25% |

USB: 10,170,013 B in and 1,955 B out.
Estimated energy: 300 × P_idle + 63.759 × (P_active − P_idle) joules.

## Day 2

Source: `run_22_day2_final_sram_simd_pace1ms.json`

| Stage | Total time | Share of scene |
|---|---:|---:|
| MFCC | 26.828 s | 8.94% |
| Word model | 1.054 s | 0.35% |
| Gesture model | 0.961 s | 0.32% |
| Detection and door rules | 0.004 s | 0.00% |
| Sending results | 0.002 s | 0.00% |
| Framing, CRC, and buffers | 35.156 s | 11.72% |
| Total busy | 64.005 s | 21.33% |

USB: 10,170,013 B in and 1,438 B out.
Estimated energy: 300 × P_idle + 64.005 × (P_active − P_idle) joules.

## Datasheet-based energy estimate

At 240 MHz and an assumed 3.3 V supply, use the modem-sleep Typ 2 column (peripheral clocks enabled) as a proxy for radio-off operation with USB active. The idle proxy is 47.6 mA with both cores idle. The busy proxy is 65.9 mA with one core running 32-bit data accesses. This gives 0.15708 W idle and 0.21747 W busy. The calculation uses measured busy time over the 300 s stream. It estimates chip energy only. USB input power, regulator losses, and embedded PSRAM current can differ from this model.

[Espressif ESP32-S3 Series Datasheet v2.2, Table 5-9](https://documentation.espressif.com/esp32_s3_datasheet_en.pdf#page=67)

- Day 1: 300 × 0.15708 + 63.759 × (0.21747 − 0.15708) = **50.97 J**.
- Day 2: 300 × 0.15708 + 64.005 × (0.21747 − 0.15708) = **50.99 J**.
