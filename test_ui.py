from streamlit.testing.v1 import AppTest

app = AppTest.from_file("app.py", default_timeout=45).run()
assert not app.exception and app.metric[0].value == "30"
app.radio[0].set_value("Hors délai").run()
assert not app.exception
app.selectbox[2].set_value("D-043").run()
assert "À corriger" in str([m.value for m in app.markdown])
app.button[0].click().run()
assert not app.exception and "inchangé" in str([m.value for m in app.success])
print("Filtre, trace et relance vérifiés.")
