"""Split Tox to GitHub Actions

This is a small script to split a tox.ini config file into multiple GitHub actions configuration files.
This way each framework defined in tox.ini will get its own GitHub actions configuration file
which allows them to be run in parallel in GitHub actions.

This will generate/update several configuration files, that need to be commited to Git afterwards.
Whenever tox.ini is changed, this script needs to be run.

Usage:
    python split-tox-gh-actions.py [--fail-on-changes]

If the parameter `--fail-on-changes` is set, the script will raise a RuntimeError in case the yaml
files have been changed by the scripts execution. This is used in CI to check if the yaml files
represent the current tox.ini file. (And if not the CI run fails.)
"""

import configparser
import hashlib
import sys
from collections import defaultdict
from glob import glob
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent.parent / ".github" / "workflows"
TOX_FILE = Path(__file__).resolve().parent.parent.parent / "tox.ini"
TEMPLATE_DIR = Path(__file__).resolve().parent
TEMPLATE_FILE = TEMPLATE_DIR / "ci-yaml.txt"
TEMPLATE_FILE_SERVICES = TEMPLATE_DIR / "ci-yaml-services.txt"
TEMPLATE_FILE_SETUP_DB = TEMPLATE_DIR / "ci-yaml-setup-db.txt"
TEMPLATE_FILE_AWS_CREDENTIALS = TEMPLATE_DIR / "ci-yaml-aws-credentials.txt"
TEMPLATE_SNIPPET_TEST = TEMPLATE_DIR / "ci-yaml-test-snippet.txt"
TEMPLATE_SNIPPET_TEST_PY27 = TEMPLATE_DIR / "ci-yaml-test-py27-snippet.txt"

FRAMEWORKS_NEEDING_POSTGRES = [
    "django",
    "asyncpg",
]

FRAMEWORKS_NEEDING_CLICKHOUSE = [
    "clickhouse_driver",
]

FRAMEWORKS_NEEDING_AWS = [
    "aws_lambda",
]

MATRIX_DEFINITION = """
    strategy:
      fail-fast: false
      matrix:
        python-version: [{{ python-version }}]
        # python3.6 reached EOL and is no longer being supported on
        # new versions of hosted runners on Github Actions
        # ubuntu-20.04 is the last version that supported python3.6
        # see https://github.com/actions/setup-python/issues/544#issuecomment-1332535877
        os: [ubuntu-20.04]
"""

ADDITIONAL_USES_CLICKHOUSE = """\

      - uses: getsentry/action-clickhouse-in-ci@v1
"""

CHECK_NEEDS = """\
    needs: test
"""
CHECK_NEEDS_PY27 = """\
    needs: [test, test-py27]
"""

CHECK_PY27 = """\
      - name: Check for 2.7 failures
        if: contains(needs.test-py27.result, 'failure')
        run: |
          echo "One of the dependent jobs has failed. You may need to re-run it." && exit 1
"""


def write_yaml_file(
    template,
    current_framework,
    python_versions,
):
    """Write the YAML configuration file for one framework to disk."""
    py_versions = [py.replace("py", "") for py in python_versions]
    py27_supported = "2.7" in py_versions

    test_loc = template.index("{{ test }}\n")
    f = open(TEMPLATE_SNIPPET_TEST, "r")
    test_snippet = f.readlines()
    template = template[:test_loc] + test_snippet + template[test_loc + 1 :]
    f.close()

    test_py27_loc = template.index("{{ test_py27 }}\n")
    if py27_supported:
        f = open(TEMPLATE_SNIPPET_TEST_PY27, "r")
        test_py27_snippet = f.readlines()
        template = (
            template[:test_py27_loc] + test_py27_snippet + template[test_py27_loc + 1 :]
        )
        f.close()

        py_versions.remove("2.7")
    else:
        template.pop(test_py27_loc)

    out = ""
    py27_test_part = False
    for template_line in template:
        if template_line.strip() == "{{ strategy_matrix }}":
            m = MATRIX_DEFINITION
            m = m.replace("{{ framework }}", current_framework).replace(
                "{{ python-version }}", ",".join([f'"{v}"' for v in py_versions])
            )
            out += m

        elif template_line.strip() == "{{ services }}":
            if current_framework in FRAMEWORKS_NEEDING_POSTGRES:
                f = open(TEMPLATE_FILE_SERVICES, "r")
                lines = [
                    line.replace(
                        "{{ postgres_host }}",
                        "postgres" if py27_test_part else "localhost",
                    )
                    for line in f.readlines()
                ]
                out += "".join(lines)
                f.close()

        elif template_line.strip() == "{{ setup_postgres }}":
            if current_framework in FRAMEWORKS_NEEDING_POSTGRES:
                f = open(TEMPLATE_FILE_SETUP_DB, "r")
                out += "".join(f.readlines())

        elif template_line.strip() == "{{ aws_credentials }}":
            if current_framework in FRAMEWORKS_NEEDING_AWS:
                f = open(TEMPLATE_FILE_AWS_CREDENTIALS, "r")
                out += "".join(f.readlines())

        elif template_line.strip() == "{{ additional_uses }}":
            if current_framework in FRAMEWORKS_NEEDING_CLICKHOUSE:
                out += ADDITIONAL_USES_CLICKHOUSE

        elif template_line.strip() == "{{ check_needs }}":
            if py27_supported:
                out += CHECK_NEEDS_PY27
            else:
                out += CHECK_NEEDS

        elif template_line.strip() == "{{ check_py27 }}":
            if py27_supported:
                out += CHECK_PY27

        else:
            if template_line.strip() == "test-py27:":
                py27_test_part = True

            out += template_line.replace("{{ framework }}", current_framework)

    # write rendered template
    if current_framework == "common":
        outfile_name = OUT_DIR / f"test-{current_framework}.yml"
    else:
        outfile_name = OUT_DIR / f"test-integration-{current_framework}.yml"

    print(f"Writing {outfile_name}")
    f = open(outfile_name, "w")
    f.writelines(out)
    f.close()


def get_yaml_files_hash():
    """Calculate a hash of all the yaml configuration files"""

    hasher = hashlib.md5()
    path_pattern = (OUT_DIR / "test-integration-*.yml").as_posix()
    for file in glob(path_pattern):
        with open(file, "rb") as f:
            buf = f.read()
            hasher.update(buf)

    return hasher.hexdigest()


def main(fail_on_changes):
    """Create one CI workflow for each framework defined in tox.ini"""
    config = configparser.ConfigParser()
    config.read(TOX_FILE)

    # Get current hash of yaml files if we need to check for changes
    old_hash = get_yaml_files_hash() if fail_on_changes else None

    # Get all frameworks from tox.ini
    envlist = config["tox"]["envlist"].split("\n")
    frameworks = defaultdict(list)
    for env in envlist:
        env = env.strip()
        if not env:
            continue
        # Split framework and python version (e.g. "django-py38" -> "django", "py38")
        parts = env.split("-")
        if len(parts) >= 2 and parts[-1].startswith("py"):
            framework = "-".join(parts[:-1])
            py_version = parts[-1]
            frameworks[framework].append(py_version)

    # Read template file
    with open(TEMPLATE_FILE, "r") as f:
        template = f.readlines()

    # Create output directory if it doesn't exist
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Generate workflow files for each framework
    for framework, py_versions in frameworks.items():
        write_yaml_file(template, framework, py_versions)

    # Check if files were changed if requested
    if fail_on_changes:
        new_hash = get_yaml_files_hash()
        if old_hash != new_hash:
            raise RuntimeError(
                "The yaml files have changed. Please run this script and commit the changes."
            )


if __name__ == "__main__":
    fail_on_changes = (
        True if len(sys.argv) == 2 and sys.argv[1] == "--fail-on-changes" else False
    )
    main(fail_on_changes)
