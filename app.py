import streamlit as st
from traitement import (
    charger,
    FIN,
    FIRST,
    photo,
    tendance,
    stats,
    csv_excel,
    datetime,
    pd,
    DATA,
)
import altair as alt

st.set_page_config(page_title="File documentaire", layout="wide")
st.markdown(
    """<style>
.block-container{max-width:1390px;padding-top:3rem;padding-bottom:2rem}
[data-testid="stMetric"]{border:1px solid #d5dfeb;border-radius:12px;padding:12px 18px;background:white}
[data-testid="stMetricValue"]{font-variant-numeric:tabular-nums;color:#143661}
h1{font-size:35px!important;letter-spacing:-.9px;padding:0!important}
h3{font-size:20px!important}
.stTabs [role="tab"] p{font-size:16px;font-weight:600}
</style>""",
    unsafe_allow_html=True,
)
st.markdown(
    """<div style="background:#122c50;color:white;padding:24px 32px;border-radius:13px;border-left:7px solid #09c8b1;margin:4px 0 6px">
<div style="color:#7dede4;letter-spacing:2px;font-size:12px;font-weight:700">DÉMATÉRIALISATION &nbsp; / &nbsp; NOVEMBRE 2026 &nbsp; / &nbsp; SIMULATION</div>
<div style="font-size:34px;font-weight:650;letter-spacing:-1px">Quels dossiers faut-il relancer ?</div>
<div style="color:#d8e6ff;font-size:15px">Suivez le stock à la clôture du jour et retrouvez chaque changement de statut.</div></div>""",
    unsafe_allow_html=True,
)
a, b, c = st.columns([1.2, 1, 1])
date = a.date_input(
    "Arrêté à 23 h 59 min 59 s",
    FIN.date(),
    min_value=FIRST.date(),
    max_value=FIN.date(),
    format="DD/MM/YYYY",
)
jour = datetime.combine(date, FIN.time())
db, audit = charger()
allrows = photo(db, jour)
equipe = b.selectbox("Équipe", ["Toutes"] + sorted(allrows.equipe.unique()))
canal = c.selectbox("Canal", ["Tous"] + sorted(allrows.canal.unique()))
df = allrows
if equipe != "Toutes":
    df = df[df.equipe == equipe]
if canal != "Tous":
    df = df[df.canal == canal]
k = stats(df)


def duree(k):
    return "N/D" if k is None else f"{k:g} h".replace(".", ",")


values = [
    ("Stock ouvert", k["ouverts"]),
    ("Hors délai", k["retard"]),
    (
        "Part en retard",
        f"{100 * k['retard'] / k['ouverts']:.1f} %".replace(".", ",")
        if k["ouverts"]
        else "N/D",
    ),
    ("Dossiers clos", k["clos"]),
    ("Médiane des clos", duree(k["mediane"])),
    ("P90 des clos", duree(k["p90"])),
]
for col, (name, v) in zip(st.columns(len(values)), values):
    col.metric(name, v)


@st.cache_data(show_spinner=False)
def courbe(jour, equipe, canal, signature):
    store, _ = charger()
    try:
        return tendance(store, jour, equipe, canal)
    finally:
        store.close()


synthese, file, trace = st.tabs(
    ["Vue responsable", "File priorisée", "Historique et contrôles"]
)
with synthese:
    left, right = st.columns([1.65, 1])
    with left:
        st.subheader("Dossiers ouverts en fin de journée")
        hist = courbe(
            jour, equipe, canal, tuple(f.stat().st_mtime_ns for f in DATA.glob("*.csv"))
        )
        h = hist.rename(columns={"ouverts": "Ouverts", "retard": "Hors délai"}).melt(
            "jour", ["Ouverts", "Hors délai"], "État", "Dossiers"
        )
        chart = (
            alt.Chart(h)
            .mark_line(point=True, strokeWidth=2.7)
            .encode(
                x=alt.X(
                    "jour:T", title=None, axis=alt.Axis(format="%d/%m", tickCount=8)
                ),
                y=alt.Y("Dossiers:Q", title=None),
                color=alt.Color(
                    "État:N",
                    scale=alt.Scale(
                        domain=["Ouverts", "Hors délai"], range=["#087e88", "#db623a"]
                    ),
                    legend=alt.Legend(orient="bottom", title=None),
                ),
                tooltip=[alt.Tooltip("jour:T", format="%d/%m"), "État", "Dossiers"],
            )
            .properties(height=225)
        )
        st.altair_chart(chart, width="stretch")
    with right:
        st.subheader("Priorités par équipe")
        agg = (
            df.groupby("equipe", as_index=False)
            .agg(Ouverts=("ouvert", "sum"), Retards=("hors_delai", "sum"))
            .sort_values("Retards", ascending=False)
        )
        st.dataframe(
            agg.rename(columns={"equipe": "Équipe"}), hide_index=True, width="stretch"
        )
        if k["retard"]:
            st.warning(
                f"À traiter en premier  ·  {df.iloc[0].doc_id}  /  {df.iloc[0].equipe}  /  {df.iloc[0].action}"
            )
        else:
            st.success("Aucun retard ouvert dans la sélection.")
    st.caption(
        "Le délai commence à la réception, week-ends compris. La médiane et le 90e percentile portent sur les seuls dossiers clos. Les arrivées tardives peuvent réviser un arrêté historique."
    )
with file:
    st.subheader("Actions par échéance")
    scope = st.radio(
        "Périmètre",
        ["Tous les ouverts", "Hors délai", "À corriger"],
        horizontal=True,
        label_visibility="collapsed",
    )
    f = df[df.ouvert == 1].copy()
    if scope == "Hors délai":
        f = f[f.hors_delai == 1]
    if scope == "À corriger":
        f = f[f.defaut.notna()]
    f["motif"] = f.defaut.fillna(
        f.hors_delai.map({1: "Délai dépassé", 0: "Dans les délais"})
    )
    f = f[["doc_id", "equipe", "action", "motif", "etat", "type", "echeance", "heures"]]
    f.columns = [
        "Dossier",
        "Équipe",
        "Action",
        "Motif",
        "État du flux",
        "Type",
        "Échéance",
        "Âge (h)",
    ]
    st.download_button(
        f"Exporter la sélection ({len(f)} dossiers)",
        csv_excel(f),
        "actions.csv",
        "text/csv",
    )
    st.dataframe(f, hide_index=True, width="stretch")
with trace:
    ids = df.doc_id.tolist()
    if ids:
        doc = st.selectbox(
            "Dossier", ids, index=ids.index("D-042") if "D-042" in ids else 0
        )
        row = df.set_index("doc_id").loc[doc]
        st.write(
            f"**{doc}**  /  {row.etat}  /  {row.action}  /  {row.defaut or 'Champs requis présents'}"
        )
        t = audit[
            (audit.doc_id == doc)
            & (audit.controle == "Admis")
            & (audit.horodatage <= str(jour))
        ]
        ordre = st.radio(
            "Trier les événements", ["Heure métier", "Heure d’arrivée"], horizontal=True
        )
        st.dataframe(
            t.sort_values("horodatage" if ordre == "Heure métier" else "recu_systeme"),
            hide_index=True,
            width="stretch",
        )
    st.subheader("Contrôles du lot complet de novembre")
    st.caption(
        "Le journal brut comprend tous les événements, y compris les refus. Une clé en collision reste en quarantaine."
    )
    if st.button("Rejouer les fichiers une seconde fois"):
        other, j = charger(relances=2)
        same = allrows.equals(photo(other, jour))
        other.close()
        if same:
            st.success(
                f"Arrêté inchangé  ·  {(j.controle == 'Admis').sum()} événements uniques admis après deux lectures."
            )
        else:
            st.error("Écart de rejeu détecté.")
    st.dataframe(audit[audit.controle != "Admis"], hide_index=True, width="stretch")
    st.download_button("Journal complet", csv_excel(audit), "audit.csv", "text/csv")
db.close()
