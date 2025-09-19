import serial
import struct
import threading


class HxTTSSerialProtocol:

    # Command codes
    REG_VERSION = (0x00, 4)
    REG_STATUS = (0x04, 1)
    REG_ERR = (0x05, 1)
    REG_CMD = (0x06, 1)
    REG_TXT_FORMAT = (0x07, 1)
    REG_SPK_GAIN = (0x08, 1)
    REG_FLAGS = (0x09, 1)
    REG_BUFFER_LEN = (0x0A, 2)
    REG_BUFFER_POS = (0x0C, 2)
    REG_BUFFER_STATUS = (0x0E, 1)
    REG_BUFFER_DATA = (0x0F, 1)
    REG_INT_MASK = (0x10, 1)
    REG_INT_STATUS = (0x11, 1)

    # REG_STATUS
    STATUS_READY = b'\x00'                  # Device is ready for commands
    STATUS_BUSY = b'\x01'                   # Audio generation started
    STATUS_PAUSED = b'\x02'                 # Audio generation/playback paused

    # REG_ERR
    ERR_OK = b'\x00'                        # No error
    ERR_CRC = b'\x01'                       # Incorrect checksum
    ERR_NOT_READY = b'\x02'                 # Unable to perform operation
    ERR_BUFFER_OVERFLOW = b'\x03'           # Buffer bounds check is not passed
    ERR_BUFFER_NO_MEM = b'\x04'             # Unable to allocate memory for buffer
    ERR_REG_INVALID_ADDR = b'\x05'          # Incorrect register
    ERR_REG_READ_NOT_ALLOWED = b'\x06'      # Attempt to write to read-only register
    ERR_REG_WRITE_NOT_ALLOWED = b'\x07'     # Attempt to read from write-only register
    ERR_REG_OUT_OF_BOUNDS = b'\x08'         # Register bounds check is not passed
    ERR_REG_INV_VAL = b'\x09'               # Attempt to write invalid value into register
    ERR_GEN_ERROR = b'\x0A'                 # Audio generation error
    ERR_UNKNOWN = b'\x0B'                   # Unknown

    # REG_CMD
    CMD_DEV_START = b'\x01'                 # Start generation
    CMD_DEV_STOP = b'\x02'                  # Stop generation
    CMD_DEV_PAUSE = b'\x03'                 # Pause generation
    CMD_DEV_RESUME = b'\x04'                # Resume generation, if paused before
    CMD_DEV_RESET = b'\x05'                 # Reset device to defaults
    CMD_DEV_FULL_RESET = b'\x06'            # Hardware reset
    CMD_BUFFER_ALLOCATE = b'\x07'           # Allocate buffer
    CMD_BUFFER_RESET = b'\x08'              # Reset buffer

    # REG_BUFFER_STATUS
    BUFFER_STATUS_EMPTY = b'\x00'           # Buffer is not allocated
    BUFFER_STATUS_READY = b'\x01'           # Buffer is ready to write data
    BUFFER_STATUS_LOCKED = b'\x02'          # The buffer blocked from modification

    def __init__(self, port, baudrate=921600, timeout=1):
        self.ser = serial.Serial(port, baudrate, timeout=timeout)
        self.lock = threading.Lock()

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    # CRC-16-CCITT
    def _calc_checksum(self, data: bytes) -> int:
        crc = 0xFFFF
        for byte in data:
            crc ^= (byte << 8)
            for _ in range(8):
                if crc & 0x8000:
                    crc = (crc << 1) ^ 0x1021
                else:
                    crc <<= 1
                crc &= 0xFFFF
        return crc

    def set_reg(self, reg: int, payload: bytes = b''):
        packet = b'\x01\x48'
        packet += struct.pack('B', reg[0])
        packet += struct.pack('B', len(payload))
        packet += payload
        checksum = self._calc_checksum(packet[1:])  # Exclude SOF
        packet += struct.pack('>H', checksum)
        with self.lock:
            self.ser.write(packet)
            self.ser.flush()

    def get_reg(self, reg):
        addr = reg[0]
        width = reg[1]
        packet = b'\x01\x49'
        packet += struct.pack('B', addr)
        packet += struct.pack('B', width)
        checksum = self._calc_checksum(packet[1:])  # Exclude SOF
        packet += struct.pack('>H', checksum)
        with self.lock:
            self.ser.write(packet)
            self.ser.flush()

            # wait for header
            while True:
                if self.ser.read(1) == b'\x01':
                    if self.ser.read(1) == b'\x49':
                        break

            read_reg = struct.unpack('B', self.ser.read(1))[0]
            read_len = struct.unpack('B', self.ser.read(1))[0]

            payload = self.ser.read(read_len)
            crc16 = self.ser.read(2)

            assert read_reg == addr
            assert read_len == width

            return payload

    def say(self, text: str):
        payload = text.encode('utf-8')
        self.set_reg(self.REG_CMD, self.CMD_BUFFER_RESET)
        self.set_reg(self.REG_BUFFER_LEN, struct.pack('<H', len(payload)))
        self.set_reg(self.REG_CMD, self.CMD_BUFFER_ALLOCATE)
        self.set_reg(self.REG_BUFFER_DATA, payload)
        self.set_reg(self.REG_CMD, self.CMD_DEV_START)

    def set_volume(self, volume: int):
        assert 0 <= volume <= 10
        self.set_reg(self.REG_SPK_GAIN, struct.pack('B', volume))

    def wait_ready(self):
        while True:
            status = self.get_reg(self.REG_STATUS)
            if status == self.STATUS_READY:
                break


if __name__ == "__main__":
    hx_tts = HxTTSSerialProtocol('/dev/ttyUSB0')

    version = hx_tts.get_reg(HxTTSSerialProtocol.REG_VERSION)
    print("version=", version)

    for v in [3, 7, 10]:
        print(f"Setting volume to {v}")
        hx_tts.set_volume(v)
        hx_tts.say(
            "Once upon a time a daughter complained to her father that her life was miserable "
            "and that she didn’t know how she was going to make it. She was tired of fighting "
            "and struggling all the time."
        )
        hx_tts.wait_ready()
