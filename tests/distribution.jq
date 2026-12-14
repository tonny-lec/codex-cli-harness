# Check a completed Distribution run from gh run view --json event,headBranch,jobs,conclusion.
["Build and test linux-arm64", "Build and test linux-x86_64"] as $linux
| ["Build and test darwin-arm64", "Build and test darwin-x86_64"] as $macos
| ["Test published Homebrew formula on macos-15",
   "Test published Homebrew formula on macos-15-intel"] as $brew
| (.event == "workflow_dispatch") as $manual
| (.headBranch == "main") as $main
| ($linux + (if $main or $manual then $macos else [] end)
          + (if $main and $manual then $brew else [] end) | sort) as $expected
| ([.jobs[] | select(.conclusion != "skipped") | .name] | sort) as $actual
| if $actual != $expected then error("expected \($expected), got \($actual)")
  elif .conclusion != "success" then error("run did not succeed")
  else true end
