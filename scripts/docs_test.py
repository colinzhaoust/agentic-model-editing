"""Execute docs, README and Space tests even after a failure; next read docs/testing.md."""
import subprocess
import sys


def main():
    failed = False
    for directory in ('tests/docs', 'tests/space'):
        result = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', directory, '-t', '.'])
        print('SUMMARY ' + directory + ': ' + ('PASS' if result.returncode == 0 else 'FAIL'), flush=True)
        failed |= bool(result.returncode)
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
