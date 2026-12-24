import unittest

from demo_check import scan


def packed(text, bit, encoding="utf-8"):
    data = b"\x01\x02" + text.encode(encoding) + b"\x03\x04"
    return (int.from_bytes(data, "little") << bit).to_bytes(len(data) + 1, "little")


class DemoCheckTests(unittest.TestCase):
    def test_finds_text_at_every_bit(self):
        for bit in range(8):
            for encoding in ("utf-8", "utf-16-le"):
                self.assertEqual(scan(packed("My-PC", bit, encoding), {"name": "MY-pc"}), ["name"])

    def test_finds_an_address(self):
        for bit in range(8):
            for encoding in ("utf-8", "utf-16-le"):
                self.assertEqual(scan(packed("192.168.1.20", bit, encoding), {}), ["an IP address"])

    def test_clean_file(self):
        self.assertEqual(scan(packed("1;0.1.0.11;Lvl_Crash;0;1;7;12.500", 3), {"name": "My-PC"}, "0.1.0.11"), [])
        self.assertEqual(scan(packed("PLAYER-257 999.1.1.1", 0), {"name": "My-PC"}), [])


if __name__ == "__main__":
    unittest.main()
