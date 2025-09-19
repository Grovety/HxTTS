import serial
import struct
import threading


class HxTTSSerialProtocol:

    # Command codes
    VERSION = (0x00, 4)
    STATUS = (0x04, 1)
    ERR = (0x05, 1)
    CMD = (0x06, 1)
    TXT_FORMAT = (0x07, 1)
    SPK_GAIN = (0x08, 1)
    FLAGS = (0x09, 1)
    BUFFER_LEN = (0x0A, 2)
    BUFFER_POS = (0x0C, 2)
    BUFFER_STATUS = (0x0E, 1)
    BUFFER_DATA = (0x0F, 1)
    INT_MASK = (0x10, 1)
    INT_STATUS = (0x11, 1)

    # Device commands
    CMD_DEV_START = b'\x01'           # Start generation
    CMD_DEV_STOP = b'\x02'            # Stop generation
    CMD_DEV_PAUSE = b'\x03'           # Pause generation
    CMD_DEV_RESUME = b'\x04'          # Resume generation, if paused before
    CMD_DEV_RESET = b'\x05'           # Reset device to defaults
    CMD_DEV_FULL_RESET = b'\x06'      # Hardware reset
    CMD_BUFFER_ALLOCATE = b'\x07'     # Allocate buffer
    CMD_BUFFER_RESET = b'\x08'        # Reset buffer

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
        self.set_reg(self.CMD, self.CMD_BUFFER_RESET)
        self.set_reg(self.BUFFER_LEN, struct.pack('<H', len(payload)))
        self.set_reg(self.CMD, self.CMD_BUFFER_ALLOCATE)
        self.set_reg(self.BUFFER_DATA, payload)
        self.set_reg(self.CMD, self.CMD_DEV_START)


if __name__ == "__main__":
    hx_tts = HxTTSSerialProtocol('/dev/ttyUSB0')

    version = hx_tts.get_reg(HxTTSSerialProtocol.VERSION)
    print("version=", version)

    hx_tts.say("Once upon a time a daughter complained to her father that her life was miserable "
               "and that she didn’t know how she was going to make it. She was tired of fighting "
               "and struggling all the time.")
