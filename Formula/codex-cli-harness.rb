class CodexCliHarness < Formula
  desc "Review Codex CLI plugin setup and suggest project checks"
  homepage "https://github.com/tonny-lec/codex-cli-harness"
  version "0.2.0"
  license "MIT"

  on_macos do
    on_arm do
      url "https://github.com/tonny-lec/codex-cli-harness/releases/download/v0.2.0/codex-harness-0.2.0-darwin-arm64.tar.gz"
      sha256 "7bf6493885f0674c2013be5d84541216fc1f2b9476c81cf6a77a62410a1f09df"
    end

    on_intel do
      url "https://github.com/tonny-lec/codex-cli-harness/releases/download/v0.2.0/codex-harness-0.2.0-darwin-x86_64.tar.gz"
      sha256 "6f7fd5cf06c652ca67996b7d71f836358e328bef95e83ffa4ba7c2324b48d00a"
    end
  end

  on_linux do
    on_arm do
      url "https://github.com/tonny-lec/codex-cli-harness/releases/download/v0.2.0/codex-harness-0.2.0-linux-arm64.tar.gz"
      sha256 "4ef0651fc0b213e7f89708ecc38bd58542f96a635b34246d21bfe9659572a2b7"
    end

    on_intel do
      url "https://github.com/tonny-lec/codex-cli-harness/releases/download/v0.2.0/codex-harness-0.2.0-linux-x86_64.tar.gz"
      sha256 "cee612365ad93ae46f8ffdc6afea38e0fd2f163522c42e170d6f2f0b3bbb34c7"
    end
  end

  def install
    bin.install "codex-harness"
    doc.install "THIRD_PARTY_NOTICES.txt"
  end

  def caveats
    <<~EOS
      To preview installation of the Codex plugin, run
        codex-harness setup --dry-run
      To inspect an existing installation, run
        codex-harness status
    EOS
  end

  test do
    assert_match "0.2.0", shell_output("#{bin}/codex-harness --version")
    assert_match "harness@codex-cli-harness", shell_output("#{bin}/codex-harness setup --dry-run")
    (testpath/"go.mod").write "module example.com/demo\n"
    assert_match "go test ./...", shell_output("#{bin}/codex-harness suggest")
  end
end
