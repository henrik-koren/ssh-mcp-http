"""Unit tests — no SSH server required."""
import base64
import pytest

from ssh_mcp_http.server import decode_private_key, parse_pkey, wrap_sudo, run_ssh

# ---------------------------------------------------------------------------
# decode_private_key
# ---------------------------------------------------------------------------

FAKE_PEM = "-----BEGIN RSA PRIVATE KEY-----\nABCDEF==\n-----END RSA PRIVATE KEY-----"


class TestDecodePrivateKey:
    def test_raw_pem_returned_unchanged(self):
        assert decode_private_key(FAKE_PEM) == FAKE_PEM

    def test_pem_with_leading_whitespace_detected(self):
        assert decode_private_key("  " + FAKE_PEM) == "  " + FAKE_PEM

    def test_base64_encoded_pem_decoded(self):
        encoded = base64.b64encode(FAKE_PEM.encode()).decode()
        assert decode_private_key(encoded) == FAKE_PEM

    def test_invalid_base64_returned_as_is(self):
        raw = "not-a-key-at-all"
        assert decode_private_key(raw) == raw

    def test_base64_that_decodes_to_non_pem_returned_as_is(self):
        # Valid base64 but not a PEM block
        encoded = base64.b64encode(b"just some random data").decode()
        assert decode_private_key(encoded) == encoded


# ---------------------------------------------------------------------------
# wrap_sudo
# ---------------------------------------------------------------------------

class TestWrapSudo:
    def test_no_password_uses_sudo_n(self):
        assert wrap_sudo("ls -la") == "sudo -n sh -c 'ls -la'"

    def test_with_password_uses_printf_pipe(self):
        result = wrap_sudo("ls -la", "secret")
        assert "printf" in result
        assert "sudo" in result
        assert "-S" in result
        assert "secret" in result

    def test_single_quotes_in_command_escaped(self):
        result = wrap_sudo("echo 'hello'")
        # The raw single-quote must not break the shell quoting
        assert "echo 'hello'" not in result
        assert "echo '\\''hello'\\''" in result

    def test_single_quotes_in_sudo_password_escaped(self):
        result = wrap_sudo("id", "p'ass")
        assert "p'ass" not in result
        assert "p'\\''ass" in result


# ---------------------------------------------------------------------------
# run_ssh — validation only (no network)
# ---------------------------------------------------------------------------

class TestRunSshValidation:
    def test_raises_when_no_auth_provided(self):
        with pytest.raises(ValueError, match="password or private_key"):
            run_ssh("localhost", 22, "user", "echo hi")

    def test_raises_with_none_password_and_none_key(self):
        with pytest.raises(ValueError):
            run_ssh("localhost", 22, "user", "id", password=None, private_key=None)


# ---------------------------------------------------------------------------
# parse_pkey — invalid input
# ---------------------------------------------------------------------------

class TestParsePkey:
    def test_raises_on_garbage_input(self):
        with pytest.raises(ValueError, match="Unrecognised private key"):
            parse_pkey("this is not a key")
