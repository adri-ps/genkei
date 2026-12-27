from pathlib import Path

import pytest

from genkei.dictionary import Dictionary, Entry, parse_jmdict

SAMPLE_XML = Path(__file__).parent / "fixtures" / "jmdict_sample.xml"
JMDICT_PATH = Path(__file__).resolve().parent.parent / "data" / "JMdict_e"


@pytest.fixture(scope="session")
def sample_xml_path() -> Path:
    return SAMPLE_XML


@pytest.fixture(scope="session")
def sample_dictionary(sample_xml_path: Path) -> Dictionary:
    return Dictionary.from_jmdict(sample_xml_path)


@pytest.fixture(scope="session")
def jmdict_path() -> Path:
    if not JMDICT_PATH.exists():
        pytest.skip("data/JMdict_e not available")
    return JMDICT_PATH


@pytest.fixture(scope="session")
def jmdict_entries(jmdict_path: Path) -> tuple[Entry, ...]:
    return tuple(parse_jmdict(jmdict_path))


@pytest.fixture(scope="session")
def jmdict_dictionary(jmdict_entries: tuple[Entry, ...]) -> Dictionary:
    return Dictionary(jmdict_entries)
