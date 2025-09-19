# HxTTS Communication Protocol Specification

> NOTE: **Protocol revision: 0.1.0**

## Overview

This document describes the serial communication protocol used for the HxTTS device. The protocol uses a structured frame format with CRC validation.

## Frame Structure

All communication occurs in fixed-format frames with the following layout:

| Field        | Size (bytes) | Description                | Value/Notes                    |
| ------------ | ------------ | -------------------------- | ------------------------------ |
| **SOF**      | 1            | Start of Frame marker      | Fixed value: `0x01` (SOH)      |
| **RW_FLAG**  | 1            | R/W flag                   | Action type: read (`0x49`) or write (`0x48`)     |
| **REG**      | 1            | Target register address    | Register to read/write         |
| **LEN**      | 1            | Payload length             | `0` to `255` (0 = no payload)  |
| **PAYLOAD**  | 0-255        | Data payload               | Present only if `LEN > 0`      |
| **CRC**      | 2            | CRC (big-endian)           | CRC-16 checksum                |

### Key Frame Properties

- **Minimum frame size**: 6 bytes (SOF + DEV_ADDR + REG + LEN + CRC)
- **Maximum payload**: 255 bytes
- **Total header size**: 3 bytes (DEV_ADDR + REG + LEN)

## CRC Specification

- CRC-16-CCITT standard is used
- CRC is transmitted in **big-endian** order

## HxTTS register map specification

| Register Name     | Address | Width (bytes) | Properties |
| ----------------- | ------- | ------------- | ---------- |
| **VERSION**       | 0x00    | 4             | R          |
| **STATUS**        | 0x04    | 1             | R          |
| **ERR**           | 0x05    | 1             | RCLR       |
| **CMD**           | 0x06    | 1             | W          |
| **TXT_FORMAT**    | 0x07    | 1             | RW         |
| **SPK_GAIN**      | 0x08    | 1             | RW         |
| **FLAGS**         | 0x09    | 1             | RW         |
| **BUFFER_LEN**    | 0x0a    | 2             | RW         |
| **BUFFER_POS**    | 0x0c    | 2             | RW         |
| **BUFFER_STATUS** | 0x0e    | 1             | R          |
| **BUFFER_DATA**   | 0x0f    | 1             | W          |
| **INT_MASK**      | 0x10    | 1             | RW         |
| **INT_STATUS**    | 0x11    | 1             | RCLR       |

### **Properties**

- **R**: Read-only register
- **W**: Write-only register
- **RW**: Read-write register
- **RCLR**: Read-only with auto-clear (reading the register clears its value)

## **Description**

- **VERSION** (0x00) - Version:

    32-bit read-only register encoding firmware/hardware version in semantic versioning format.

    | Bit range | Field name | Description   |
    | --------- | ---------- | ------------- |
    | 31:24     | MAJOR      | Major version |
    | 23:16     | MINOR      | Minor version |
    | 15:0      | PATCH      | Patch version |

- **STATUS** (0x04) - Device Status.

    8-bit read-only register indicating current operational state.

    | Value | Name   | Description                      |
    | ----- | ------ | -------------------------------- |
    | 0     | READY  | Device is ready for commands     |
    | 1     | BUSY   | Audio generation started         |
    | 2     | PAUSED | Audio generation/playback paused |

- **ERR** (0x05) - Error status.

    8-bit read-only register indicating current error status. Reading auto-clears error status.

    | Value | Name                         | Description                                  |
    | ----- | ---------------------------- | -------------------------------------------- |
    | 0     | OK                           | No error                                     |
    | 1     | CRC                          | Incorrect checksum                           |
    | 2     | NOT_READY                    | Unable to perform operation                  |
    | 3     | HM_ERR_BUFFER_OVERFLOW       | Buffer bounds check is not passed            |
    | 4     | HM_ERR_BUFFER_NO_MEM         | Unable to allocate memory for buffer         |
    | 5     | HM_ERR_REG_INVALID_ADDR      | Incorrect register                           |
    | 6     | HM_ERR_REG_READ_NOT_ALLOWED  | Attempt to write to read-only register       |
    | 7     | HM_ERR_REG_WRITE_NOT_ALLOWED | Attempt to read from write-only register     |
    | 8     | HM_ERR_REG_OUT_OF_BOUNDS     | Register bounds check is not passed          |
    | 9     | HM_ERR_REG_INV_VAL           | Attempt to write invalid value into register |
    | 10    | HM_ERR_GEN_ERROR             | Audio generation error                       |
    | 11    | HM_ERR_UNKNOWN               | Unknown                                      |

    > Errors persists until explicitly read or a new error occurred

- **CMD** (0x06) - Command.

    8-bit write-only register for device control.

    | Value | Name            | Description                         |
    | ----- | --------------- | ----------------------------------- |
    | 1     | DEV_START       | Start generation                    |
    | 2     | DEV_STOP        | Stop generation                     |
    | 3     | DEV_PAUSE       | Pause generation                    |
    | 4     | DEV_RESUME      | Resume generation, if paused before |
    | 5     | DEV_RESET       | Reset device to defaults            |
    | 6     | DEV_FULL_RESET  | Hardware reset                      |
    | 7     | BUFFER_ALLOCATE | Allocate buffer                     |
    | 8     | BUFFER_RESET    | Reset buffer                        |

- **TXT_FORMAT** (0x07) - Input text format.

    8-bit wead/write register setting input text format.

    | Value | Name | Description |
    | ----- | ---- | ----------- |
    | 0     | TEXT | Plain text  |

- **SPK_GAIN** (0x08) - Speaker gain.

    8-bit read/write register setting output audio volume.

    | Value | Name         | Description             |
    | ----- | ------------ | ----------------------- |
    | 0-10  | Volume level | 0 - muted, 10 - maximum |

- **FLAGS** (0x09) - Flags.

    8-bit read/write register setting operational flags.

    | Bit range | Field name           | Description                   |
    | --------- | -------------------- | ----------------------------- |
    | 7:2       | RESERVED             | Reserved                      |
    |  1        | REPEAT               | Repeat generation             |
    |  0        | BUFFER_RESET_ON_DONE | Reset buffer after generation |

    > Mutually exclusive flags

- **BUFFER_LEN** (0x0a) - Buffer length.

    16-bit (little-endian format) read/write register specifying the number of bytes in the data buffer.

    > Little-endian
    > Valid range: 0 to 65535 (0x0000 to 0xffff)

- **BUFFER_POS** (0x0c) - Buffer pointer position.

    16-bit (little-endian format)  read/write register specifying the current position in data buffer.

    > Little-endian
    > Valid range: 0 to 65535 (0x0000 to 0xffff)
    > Should be less than **BUFFER_LEN**

- **BUFFER_STATUS** (0x0e) - Buffer status.

    8-bit read-only register indicating current buffer state.

    | Value | Name   | Description                          |
    | ----- | ------ | ------------------------------------ |
    | 0     | EMPTY  | Buffer is not allocated              |
    | 1     | READY  | Buffer is ready to write data        |
    | 2     | LOCKED | The buffer blocked from modification |

    > The buffer is locked during generation to prevent any modifications by the host.

- **BUFFER_DATA** (0x0f) - Buffer data.

    8-bit write-only register, that writes recieved data to allocated buffer.

    > Auto-incremets **BUFFER_POS** register.
    > Writing stops upon reaching **BUFFER_LEN**; attempting to exceed this limit raises an error.

- **INT_MASK**: (0x10) - Interrupt mask.

    8-bit read/write register to set interrupt conditions on **INT** pin.

    | Bit range | Field name | Description                                |
    | --------- | ---------- | ------------------------------------------ |
    | 7:2       | RESERVED   | Reserved                                   |
    |  1        | ERROR      | Raise interrupt on error                   |
    |  0        | DONE       | Raise interrupt on generation finish event |

- **INT_STATUS**: (0x11) - Interrupt status.

    8-bit read/write register to indicate source on raised interrupt. Reading auto-clears error status.

    | Bit range | Field name | Description                                |
    | --------- | ---------- | ------------------------------------------ |
    | 7:2       | RESERVED   | Reserved                                   |
    |  1        | ERROR      | Raise interrupt on error                   |
    |  0        | DONE       | Raise interrupt on generation finish event |

    > INT status bits persists until explicitly read
