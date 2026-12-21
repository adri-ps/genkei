from genkei.dictionary import Dictionary, Entry


def test_lookup_by_kanji_and_reading() -> None:
    taberu = Entry(
        id="1358280",
        kanji=("食べる",),
        readings=("たべる",),
        pos=("v1",),
        glosses=("to eat",),
    )
    dictionary = Dictionary([taberu])

    assert dictionary.lookup("食べる") == (taberu,)
    assert dictionary.lookup("たべる") == (taberu,)


def test_lookup_homophones() -> None:
    bridge = Entry(
        id="1236150",
        kanji=("橋",),
        readings=("はし",),
        pos=("n",),
        glosses=("bridge",),
    )
    chopsticks = Entry(
        id="1474630",
        kanji=("箸",),
        readings=("はし",),
        pos=("n",),
        glosses=("chopsticks",),
    )
    dictionary = Dictionary([bridge, chopsticks])

    assert dictionary.lookup("はし") == (bridge, chopsticks)


def test_lookup_missing_term_returns_empty_tuple() -> None:
    dictionary = Dictionary([])

    assert dictionary.lookup("存在しない") == ()


def test_duplicate_key_in_same_entry_is_indexed_once() -> None:
    overlap = Entry(
        id="9999999",
        kanji=("はし",),
        readings=("はし",),
        pos=("n",),
        glosses=("test overlap",),
    )
    dictionary = Dictionary([overlap])

    assert dictionary.lookup("はし") == (overlap,)
