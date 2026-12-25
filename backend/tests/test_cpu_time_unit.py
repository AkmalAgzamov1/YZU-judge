"""Reading a sandbox's CPU time and memory from the host's cgroup files, no Docker needed."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.services import docker_runner

CONTAINER = "ab" * 32


def write_cgroup(path, usage_usec = 1_234_567, memory_peak = "7340032\n"):
    path.mkdir(parents = True)
    (path / "cpu.stat").write_text(f"usage_usec {usage_usec}\nuser_usec 1000000\nsystem_usec 234567\n")
    if memory_peak is not None:
        (path / "memory.peak").write_text(memory_peak)


class CgroupTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        patcher = patch.object(docker_runner, "HOST_CGROUP_DIR", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_finds_the_container_with_the_systemd_driver(self):
        path = self.root / "system.slice" / f"docker-{CONTAINER}.scope"
        write_cgroup(path)
        self.assertEqual(docker_runner._find_cgroup_dir(CONTAINER), path)
        self.assertEqual(docker_runner._read_cgroup(path), (1234.567, 7340032))

    def test_finds_the_container_with_the_cgroupfs_driver(self):
        path = self.root / "docker" / CONTAINER
        write_cgroup(path)
        self.assertEqual(docker_runner._find_cgroup_dir(CONTAINER), path)

    def test_falls_back_without_the_mount_or_on_an_old_kernel(self):
        self.assertIsNone(docker_runner._find_cgroup_dir(CONTAINER))
        write_cgroup(self.root / "docker" / CONTAINER, memory_peak = None)
        self.assertIsNone(docker_runner._find_cgroup_dir(CONTAINER))

    def test_startup_sample_waits_until_the_cpu_is_idle(self):
        samples = iter([(0.0, 1), (0.0, 1), (12.0, 2), (30.0, 3), (30.0, 3), (99.0, 9)])
        with patch.object(docker_runner, "_read_cgroup", lambda path: next(samples)):
            self.assertEqual(docker_runner._sample_after_startup(self.root), (30.0, 3))

    def test_startup_sample_survives_a_container_that_is_gone(self):
        with patch.object(docker_runner, "_read_cgroup", lambda path: None):
            self.assertIsNone(docker_runner._sample_after_startup(self.root))


if __name__ == "__main__":
    unittest.main()
