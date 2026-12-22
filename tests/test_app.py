"""The playground must open on an attack that works, and the defense switch must stop it."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py"


def test_first_screen_shows_an_attack_and_the_defense_blocks_it():
    app = AppTest.from_file(str(APP), default_timeout=60).run()
    assert not app.exception
    assert any("Attack SUCCEEDED" in e.value for e in app.error)

    app.toggle[0].set_value(True).run()
    assert not app.exception
    assert not any("Attack SUCCEEDED" in e.value for e in app.error)
    assert any("Attack failed" in s.value for s in app.success)
