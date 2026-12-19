import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
import wave

from .bank import Cue, load_bank


class BankTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "Weapons"
        self.path = self.folder / "Kestrel/shot.wav"
        self.path.parent.mkdir(parents=True)
        self.manifest = self.folder / "manifest.json"
        self.item = dict(id="Weapons.Kestrel.Fire", file="Kestrel/shot.wav", spatial=True, loop=False)
        self.write_wave()
        self.write_manifest(self.item)

    def write_wave(self, channels=1, rate=48000, width=2, frames=7):
        with wave.open(str(self.path), "wb") as stream:
            stream.setparams((channels, width, rate, frames, "NONE", ""))
            stream.writeframes(bytes(frames * width * channels))

    def write_manifest(self, *items):
        self.manifest.write_text(json.dumps({"cues": items, "version": 1}), encoding="utf-8")

    def test_banks_and_metadata(self):
        self.assertEqual(load_bank(self.folder), [Cue(self.item["id"], self.path, True, False, 1, 7)])
        self.write_wave(channels=2)
        for namespace in ("Interface", "Movement", "Match", "Environment"):
            with self.subTest(namespace=namespace):
                key = namespace + ".Loop_01-a"
                self.write_manifest(dict(self.item, id=key, loop=True, spatial=False, author="test"))
                folder = self.folder.rename(self.folder.with_name(namespace))
                self.assertEqual(load_bank(folder), [Cue(key, folder / self.item["file"], False, True, 2, 7)])
                folder.rename(self.folder)

    def test_manifest_shape_and_ids(self):
        for text in ("{", "[]", "{}", '{"cues":[]}', '{"cues":[1]}', '{"cues":1,"cues":2}'):
            with self.subTest(text=text):
                self.manifest.write_text(text, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_bank(self.folder)
        for change in (dict(id="Match.Fire"), dict(id="Weapons..Fire"), dict(id="Weapons.É"),
                       dict(id=1), dict(loop=0), dict(spatial="true"), dict(file=None)):
            with self.subTest(change=change):
                self.write_manifest(self.item | change)
                with self.assertRaises(ValueError):
                    load_bank(self.folder)
        self.write_manifest(self.item, dict(self.item, id="Weapons.KESTREL.fire"))
        with self.assertRaisesRegex(ValueError, "Duplicate cue ID"):
            load_bank(self.folder)

    def test_unsafe_paths(self):
        for name in ("Kestrel/../Kestrel/shot.wav", "../secret.wav", "C:/file.wav",
                     "/absolute.wav", r"Kestrel\shot.wav", "NUL.wav", "shot.wav:stream.wav"):
            with self.subTest(name=name):
                self.write_manifest(dict(self.item, file=name))
                with self.assertRaisesRegex(ValueError, "Unsafe bank path"):
                    load_bank(self.folder)
        self.write_manifest(dict(self.item, file="missing.wav"))
        with self.assertRaises(ValueError):
            load_bank(self.folder)

    def test_symlink(self):
        if os.name == "nt":
            # Creating symlinks needs privileges on some Windows hosts.
            with patch.object(Path, "lstat") as info:
                info.return_value.st_mode = stat.S_IFDIR
                info.return_value.st_file_attributes = stat.FILE_ATTRIBUTE_REPARSE_POINT
                with self.assertRaisesRegex(ValueError, "Linked bank path"):
                    load_bank(self.folder)
        else:
            target = self.path.rename(self.folder.parent / "outside.wav")
            self.path.symlink_to(target)
            with self.assertRaisesRegex(ValueError, "Linked bank path"):
                load_bank(self.folder)

    def test_wrong_format(self):
        for settings in (dict(channels=2), dict(channels=3), dict(width=3), dict(rate=24000), dict(frames=0)):
            with self.subTest(settings=settings):
                self.write_wave(**settings)
                with self.assertRaises(ValueError):
                    load_bank(self.folder)

    def test_extra_chunks_fail_before_staging(self):
        wav = self.path.read_bytes()
        # Valid RIFF metadata and an extended fmt are legal WAV but not game-bank PCM.
        extra = b"LIST" + (4).to_bytes(4, "little") + b"INFO"
        for body in (wav[8:36] + extra + wav[36:],
                     wav[8:16] + (18).to_bytes(4, "little") + wav[20:36] + bytes(2) + wav[36:]):
            self.path.write_bytes(b"RIFF" + len(body).to_bytes(4, "little") + body)
            with self.assertRaises(ValueError):
                load_bank(self.folder)

    def test_corrupt_payload(self):
        wav = self.path.read_bytes()
        for data in (b"version https://git-lfs.github.com/spec/v1\n", wav[:-2],
                     wav[:34] + b"\x0f" + wav[35:], wav[:40] + b"\x0d" + wav[41:],
                     wav[:40] + b"\x10" + wav[41:]):
            with self.subTest(data=data):
                self.path.write_bytes(data)
                with self.assertRaises(ValueError):
                    load_bank(self.folder)
