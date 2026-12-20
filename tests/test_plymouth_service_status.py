import os
import subprocess
from pathlib import Path


def test_footer_tracks_running_service_jobs_and_clears_between_jobs(tmp_path):
    helper = Path(__file__).resolve().parents[1] / "runtime/plymouth/Chicago95-2000/service-status.sh"
    for name, body in {
        "plymouth": 'if [ "$1" = --ping ]; then [ -f "jobs-$(cat tick)" ]; else echo "$*" >> messages; fi',
        "systemctl": 'cat "jobs-$(cat tick)"',
        "sleep": "echo $(( $(cat tick) + 1 )) > tick",
    }.items():
        stub = tmp_path / name
        stub.write_text(f"#!/bin/sh\n{body}\n")
        stub.chmod(0o755)
    (tmp_path / "tick").write_text("0")
    boot = "1 local-fs.target start running\n2 later.service start waiting\n3 network.service start running\n"
    for tick, jobs in enumerate(
        [boot, boot, "", "4 plymouth-halt.service start running\n5 login.service stop running\n", ""]
    ):
        (tmp_path / f"jobs-{tick}").write_text(jobs)
    subprocess.run(
        ["sh", helper],
        cwd=tmp_path,
        env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}"},
        check=True,
        timeout=5,
    )
    assert (tmp_path / "messages").read_text().splitlines() == [
        "display-message --text=Starting network.service",
        "hide-message --text=Starting network.service",
        "display-message --text=Stopping login.service",
        "hide-message --text=Stopping login.service",
    ]
