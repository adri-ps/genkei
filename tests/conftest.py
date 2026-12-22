from pathlib import Path

import pytest

from genkei.dictionary import Dictionary

SAMPLE_XML = Path(__file__).parent / "fixtures" / "jmdict_sample.xml"


@pytest.fixture(scope="session")
def sample_xml_path() -> Path:
    return SAMPLE_XML


@pytest.fixture(scope="session")
def sample_dictionary(sample_xml_path: Path) -> Dictionary:
    return Dictionary.from_jmdict(sample_xml_path)
