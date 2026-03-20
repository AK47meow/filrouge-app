"""
FilRouge — Streamlit Dashboard
================================
Interface de veille strategique Research Multiplex.

Lancement :
  streamlit run app.py --server.port 8501

Prerequis :
  pip install streamlit plotly pyvis requests pandas
  L'API FastAPI doit tourner sur http://localhost:8000
"""

import time
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from pyvis.network import Network
import tempfile
import os
from pathlib import Path


# ── Noms de pays (ISO-3166 alpha-2 → nom complet) ─────────────────────────────
_COUNTRY_NAMES = {
    "FR":"France","DE":"Allemagne","GB":"Royaume-Uni","US":"États-Unis",
    "JP":"Japon","CN":"Chine","KR":"Corée du Sud","IT":"Italie",
    "ES":"Espagne","NL":"Pays-Bas","BE":"Belgique","CH":"Suisse",
    "SE":"Suède","DK":"Danemark","FI":"Finlande","NO":"Norvège",
    "AT":"Autriche","PL":"Pologne","CZ":"Tchéquie","PT":"Portugal",
    "IE":"Irlande","IL":"Israël","CA":"Canada","AU":"Australie",
    "BR":"Brésil","IN":"Inde","RU":"Russie","TR":"Turquie",
    "SG":"Singapour","TW":"Taïwan","HK":"Hong Kong","ZA":"Afrique du Sud",
    "MX":"Mexique","AR":"Argentine","CL":"Chili","CO":"Colombie",
    "EG":"Égypte","SA":"Arabie Saoudite","AE":"Émirats arabes unis",
    "GR":"Grèce","HU":"Hongrie","RO":"Roumanie","UA":"Ukraine",
    "SK":"Slovaquie","HR":"Croatie","SI":"Slovénie","LT":"Lituanie",
    "LV":"Lettonie","EE":"Estonie","BG":"Bulgarie","RS":"Serbie",
    "EP":"(Brevet européen)","WO":"(Brevet PCT/international)",
}
def _country_name(code):
    if not code:
        return ""
    return _COUNTRY_NAMES.get(str(code).upper(), code)


# ── Config ─────────────────────────────────────────────────────────────────────

API_BASE = os.environ.get("FILROUGE_API_BASE", "http://127.0.0.1:8000")
session = requests.Session()
session.trust_env = False

st.set_page_config(
    page_title="Projet Fil Rouge",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Styles ─────────────────────────────────────────────────────────────────────

st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=JetBrains+Mono:wght@300;400;500&display=swap');

  html, body, [class*="css"] {
    font-family: 'Syne', sans-serif;
    background-color: #0a0a0f;
    color: #e8e4d9;
  }
  .main { background-color: #0a0a0f; }
  .block-container { padding: 2rem 2.5rem; }

  [data-testid="stSidebar"] {
    background: #0f0f18 !important;
    border-right: 1px solid #1e1e2e;
  }
  [data-testid="stSidebar"] * { color: #e8e4d9 !important; }

  h1 { font-size: 2.2rem !important; font-weight: 800 !important;
       letter-spacing: -0.03em; color: #ff4444 !important; }
  h2 { font-size: 1.35rem !important; font-weight: 700 !important;
       color: #e8e4d9 !important; border-bottom: 1px solid #1e1e2e;
       padding-bottom: 0.4rem; margin-top: 1.5rem !important; }
  h3 { font-size: 1rem !important; font-weight: 600 !important;
       color: #a0998a !important; }

  [data-testid="metric-container"] {
    background: #0f0f18;
    border: 1px solid #1e1e2e;
    border-radius: 8px;
    padding: 1rem 1.2rem;
  }
  [data-testid="stMetricValue"] {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 1.8rem !important;
    color: #ff4444 !important;
  }
  [data-testid="stMetricLabel"] { color: #a0998a !important; font-size: 0.8rem !important; }

  .stButton > button {
    background: #ff4444 !important;
    color: #0a0a0f !important;
    border: none !important;
    border-radius: 6px !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    font-size: 0.85rem !important;
    padding: 0.5rem 1.2rem !important;
    transition: all 0.15s ease !important;
  }
  .stButton > button:hover { background: #ff2222 !important; transform: translateY(-1px); }
  .stButton > button[kind="secondary"] {
    background: #1e1e2e !important;
    color: #e8e4d9 !important;
    border: 1px solid #2e2e3e !important;
  }

  .stTabs [data-baseweb="tab-list"] {
    background: #0f0f18; border-bottom: 1px solid #1e1e2e; gap: 0;
  }
  .stTabs [data-baseweb="tab"] {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.75rem !important; color: #a0998a !important;
    padding: 0.6rem 1.2rem !important;
    border-bottom: 2px solid transparent;
  }
  .stTabs [aria-selected="true"] {
    color: #ff4444 !important;
    border-bottom: 2px solid #ff4444 !important;
    background: transparent !important;
  }

  [data-testid="stDataFrame"] { border: 1px solid #1e1e2e; border-radius: 8px; }

  .badge-ok    { background:#0d2e0d; color:#4ade80; border:1px solid #166534;
                 padding:2px 8px; border-radius:4px; font-size:0.75rem;
                 font-family:'JetBrains Mono',monospace; }
  .badge-error { background:#2e0d0d; color:#f87171; border:1px solid #7f1d1d;
                 padding:2px 8px; border-radius:4px; font-size:0.75rem;
                 font-family:'JetBrains Mono',monospace; }
  .badge-warn  { background:#2e2400; color:#fbbf24; border:1px solid #92400e;
                 padding:2px 8px; border-radius:4px; font-size:0.75rem;
                 font-family:'JetBrains Mono',monospace; }

  .log-box {
    background: #050508; border: 1px solid #1e1e2e; border-radius: 8px;
    padding: 1rem; font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem; color: #6ee7b7; max-height: 320px;
    overflow-y: auto; line-height: 1.6;
  }

  .q-label {
    font-family: 'Syne', sans-serif; font-size: 0.95rem; font-weight: 600;
    color: #e8e4d9; margin-bottom: 0.2rem; line-height: 1.5;
  }
  .na-block {
    background: #0f0f18; border: 1px solid #1e1e2e;
    border-left: 3px solid #3e3e4e; border-radius: 6px;
    padding: 0.8rem 1rem; font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem; color: #5e5e6e; margin-top: 0.5rem;
  }

  hr { border-color: #1e1e2e !important; }

  [data-testid="stSelectbox"] > div > div,
  [data-testid="stTextInput"] > div > div,
  textarea {
    background: #0f0f18 !important;
    border-color: #2e2e3e !important;
    color: #e8e4d9 !important;
  }
</style>
""", unsafe_allow_html=True)

# ── Helpers ────────────────────────────────────────────────────────────────────

@st.cache_data(ttl=30)
def api_get(endpoint: str) -> dict | None:
    try:
        r = session.get(f"{API_BASE}{endpoint}", timeout=60)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"Erreur API sur {endpoint}: {e}")
        return None


def api_post(endpoint: str, payload: dict = {}) -> dict | None:
    try:
        r = session.post(f"{API_BASE}{endpoint}", json=payload, timeout=60)
        if r.status_code >= 400:
            try:
                detail = r.json().get("detail")
            except Exception:
                detail = r.text
            st.error(f"Erreur API : {detail}")
            return None
        return r.json()
    except requests.Timeout:
        st.error("Erreur API : delai depasse. Le calcul demande est trop lourd pour la configuration locale actuelle.")
        return None
    except Exception as e:
        st.error(f"Erreur API : {e}")
        return None

def fetch_query(qid: str) -> dict | None:
    return api_get(f"/query/{qid}")


def api_get_with_params(endpoint: str, params: dict | None = None) -> dict | None:
    try:
        r = session.get(f"{API_BASE}{endpoint}", params=params or {}, timeout=120)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"Erreur API sur {endpoint}: {e}")
        return None

PLOT_THEME = dict(
    paper_bgcolor="#0a0a0f", plot_bgcolor="#0f0f18",
    font=dict(family="Syne, sans-serif", color="#e8e4d9", size=11),
    xaxis=dict(gridcolor="#1e1e2e", linecolor="#2e2e3e", tickcolor="#2e2e3e"),
    yaxis=dict(gridcolor="#1e1e2e", linecolor="#2e2e3e", tickcolor="#2e2e3e"),
    colorway=["#ff4444","#ff8c42","#ffd166","#06d6a0","#118ab2","#a78bfa","#f472b6"],
    margin=dict(l=40, r=20, t=40, b=40),
)

def sfig(fig):
    fig.update_layout(**PLOT_THEME)
    return fig

def q(text: str):
    st.markdown(f"<div class='q-label'>{text}</div>", unsafe_allow_html=True)
    st.markdown("")

def na(text: str = "Non disponible dans la version actuelle du POC."):
    st.markdown(f"<div class='na-block'>{text}</div>", unsafe_allow_html=True)



def render_1a():
    st.caption("Principaux laboratoires et institutions par domaine IA/deeptech, mesurés ici par le volume d'articles publiés dans chaque domaine.")
    data = fetch_query("1a_top_institutions_by_domain")
    if data and data.get("results"):
        rows = []
        for item in data["results"]:
            domain = item.get("domain")
            for rank, inst in enumerate(item.get("top_institutions", []), start=1):
                rows.append({"domain": domain, "rank": rank, **inst})
        if rows:
            df = pd.DataFrame(rows)
            domain = st.selectbox("Domaine", sorted(df["domain"].dropna().unique().tolist()), key="1a_domain")
            df_dom = df[df["domain"] == domain].sort_values("articles", ascending=True)
            fig = px.bar(df_dom, x="articles", y="name", orientation="h", color="country",
                         title=f"Top institutions — {domain}",
                         labels={"articles": "Articles", "name": "Institution", "country": "Pays"})
            st.plotly_chart(sfig(fig), width="stretch")
            st.dataframe(df[df["domain"] == domain].rename(columns={"domain":"Domaine","rank":"Rang","name":"Institution","country":"Pays","articles":"Articles","ror_id":"ROR"}),
                         hide_index=True, width="stretch")
        else:
            st.info("Aucun résultat disponible.")
    else:
        st.info("Aucun résultat disponible pour cette requête.")

def render_2a():
    st.caption("Proxy science → technologie : concepts dont les articles sont le plus souvent cités par des brevets via CITES_NPL.")
    data = fetch_query("2a_science_to_tech_by_domain")
    if data and data.get("results"):
        df = pd.DataFrame(data["results"])
        fig = px.bar(df.sort_values("transfer_ratio", ascending=True),
                     x="transfer_ratio", y="concept", orientation="h", color="citing_patents",
                     title="Concepts les plus convertis vers des brevets citants",
                     labels={"transfer_ratio":"Ratio brevet / article cité","concept":"Concept","citing_patents":"Brevets citants"})
        st.plotly_chart(sfig(fig), width="stretch")
        st.dataframe(df.rename(columns={"concept":"Concept","level":"Niveau","cited_articles":"Articles cités","citing_patents":"Brevets citants","transfer_ratio":"Ratio de transfert"}),
                     hide_index=True, width="stretch")
    else:
        st.info("Aucun résultat disponible pour cette requête.")

def render_3a():
    st.caption(
        "La requête 3a n'identifie pas directement les technologies brevetées utilisées par les startups. "
        "Elle identifie les familles de connaissances dominantes dans les institutions où coexistent "
        "activité scientifique, brevets et startups liées."
    )
    candidates = api_get("/entities/institutions/transfer_candidates")
    rows = (candidates or {}).get("results", [])
    if not rows:
        st.info("Aucune institution candidate n'a été trouvée pour cette vue locale.")
        return

    options = [r["institution"] for r in rows if r.get("institution")]
    default_idx = options.index("Politecnico di Milano") if "Politecnico di Milano" in options else 0
    institution_name = st.selectbox(
        "Institution à analyser",
        options=options,
        index=default_idx,
        key="3a_institution_name",
    )

    selected_meta = next((r for r in rows if r.get("institution") == institution_name), {})
    c1, c2, c3 = st.columns(3)
    c1.metric("Articles", selected_meta.get("n_articles", 0))
    c2.metric("Brevets", selected_meta.get("n_patents", 0))
    c3.metric("Startups liées", selected_meta.get("n_startups", 0))

    data = api_get_with_params("/analysis/3a/local", {"institution_name": institution_name})
    st.write("DEBUG data 3a", data)

    if data and data.get("results"):
        df = pd.DataFrame(data["results"])
        fig = px.bar(
            df.sort_values("n_articles", ascending=True),
            x="n_articles", y="knowledge_family", orientation="h",
            title=f"Familles de connaissances dominantes — {institution_name}",
            labels={"n_articles": "Articles", "knowledge_family": "Famille de connaissances"},
        )
        st.plotly_chart(sfig(fig), width="stretch")
        st.dataframe(
            df.rename(columns={"knowledge_family": "Famille de connaissances", "n_articles": "Articles"}),
            hide_index=True, width="stretch"
        )
    else:
        st.info("Aucun résultat local disponible pour cette institution.")

def render_4a():
    st.caption("Lecture institutionnelle multi-couches : score agrégé fondé sur publications, brevets, projets et startups reliées.")
    data = fetch_query("4a_central_actors_all_layers")
    if data and data.get("results"):
        df = pd.DataFrame(data["results"])
        fig = px.scatter(df, x="pub_degree", y="pat_degree", size="multiplex_score", color="startup_degree",
                         hover_name="institution",
                         title="Acteurs centraux toutes couches — score multiplex",
                         labels={"pub_degree":"Publications","pat_degree":"Brevets","startup_degree":"Startups liées","multiplex_score":"Score multiplex"})
        st.plotly_chart(sfig(fig), width="stretch")
        st.dataframe(df.rename(columns={"institution":"Institution","country":"Pays","pub_degree":"Publications","pat_degree":"Brevets","proj_degree":"Projets","startup_degree":"Startups liées","multiplex_score":"Score multiplex"}),
                     hide_index=True, width="stretch")
    else:
        st.info("Aucun résultat disponible pour cette requête.")

def render_5a():
    st.caption(
        "Concepts OpenAlex fins (niveaux 3 à 5) ancrés dans le périmètre IA/deeptech. "
        "Le classement privilégie ici la dynamique récente du signal marché, en comparant le signal récent "
        "(startups et investisseurs récents) au signal plus ancien, puis en normalisant cet écart par le nombre d'institutions concernées."
    )
    data = fetch_query("5a_emerging_tech_startups")
    if data and data.get("results"):
        df = pd.DataFrame(data["results"])
        fig = px.bar(
            df.sort_values("recent_delta_per_institution", ascending=True),
            x="recent_delta_per_institution", y="technology", orientation="h",
            color="recent_signal",
            title="Technologies émergentes — delta récent du signal marché par institution",
            labels={"recent_delta_per_institution": "Delta récent / institution",
                    "technology": "Technologie",
                    "recent_signal": "Signal récent"},
            hover_data={
                "level": True,
                "institutions": True,
                "recent_startups": True,
                "recent_investors": True,
                "older_startups": True,
                "older_investors": True,
                "recent_signal": True,
                "older_signal": True,
                "recent_delta_per_institution": ':.3f',
            },
            color_continuous_scale=["#1e1e2e", "#ff8c42", "#ff4444"],
        )
        fig.update_coloraxes(showscale=False)
        st.plotly_chart(sfig(fig), width="stretch")
        st.dataframe(
            df.rename(columns={
                "technology": "Technologie",
                "level": "Niveau",
                "institutions": "Institutions",
                "recent_startups": "Startups récentes",
                "recent_investors": "Investisseurs récents",
                "older_startups": "Startups anciennes",
                "older_investors": "Investisseurs anciens",
                "recent_signal": "Signal récent",
                "older_signal": "Signal ancien",
                "recent_delta_per_institution": "Delta récent / institution",
            }),
            hide_index=True, width="stretch"
        )
    else:
        st.info("Aucune technologie émergente détectée avec un signal récent suffisant.")


def render_5b():
    st.caption(
        "Concepts OpenAlex fins (niveaux 3 à 5) ancrés dans le périmètre IA/deeptech. "
        "Le ratio startups / articles met en évidence les technologies dont l'adoption entrepreneuriale est déjà forte relativement à leur visibilité académique."
    )
    data = fetch_query("5b_startups_ahead_of_literature")
    if data and data.get("results"):
        df = pd.DataFrame(data["results"])
        fig = px.bar(
            df.sort_values("startup_to_literature_ratio", ascending=True),
            x="startup_to_literature_ratio", y="technology", orientation="h",
            color="startups",
            title="Technologies adoptées par les startups avant visibilité académique forte",
            labels={"startup_to_literature_ratio": "Ratio startups / articles", "technology": "Technologie", "startups": "Startups"},
            hover_data={"level": True, "institutions": True, "startups": True, "articles": True, "startup_to_literature_ratio": ':.5f'},
            color_continuous_scale=["#1e1e2e", "#ff8c42", "#ff4444"],
        )
        fig.update_coloraxes(showscale=False)
        st.plotly_chart(sfig(fig), width="stretch")
        st.dataframe(
            df.rename(columns={"technology":"Technologie","level":"Niveau","institutions":"Institutions","startups":"Startups","articles":"Articles","startup_to_literature_ratio":"Ratio startups / articles"}),
            hide_index=True, width="stretch"
        )
    else:
        st.info("Aucune technologie ne présente pour l'instant un rapport startups / littérature suffisamment élevé.")


def render_5c():
    st.caption(
        "Concepts OpenAlex IA/deeptech actifs dans la recherche mais encore peu relayés par les startups. "
        "Un faible ratio startups / articles signale des opportunités potentiellement sous-exploitées."
    )
    data = fetch_query("5c_research_not_exploited")
    if data and data.get("results"):
        df = pd.DataFrame(data["results"])
        fig = px.scatter(
            df, x="articles", y="startups", size="articles", color="startup_to_literature_ratio",
            hover_name="technology",
            title="Thématiques actives mais encore peu exploitées par les startups",
            labels={"articles":"Articles", "startups":"Startups", "startup_to_literature_ratio":"Ratio startups / articles"},
            color_continuous_scale=["#1e1e2e", "#ff8c42", "#ff4444"],
        )
        st.plotly_chart(sfig(fig), width="stretch")
        st.dataframe(
            df.rename(columns={"technology":"Technologie","level":"Niveau","institutions":"Institutions","articles":"Articles","startups":"Startups","startup_to_literature_ratio":"Ratio startups / articles"}),
            hide_index=True, width="stretch"
        )
    else:
        st.info("Aucune thématique ne ressort avec un profil de sous-exploitation net.")


def render_2d():
    st.caption(
        "Proxy de trajectoires science → technologie : on mesure ici, pour des concepts IA/deeptech, la proportion d'articles cités par au moins un brevet via CITES_NPL."
    )
    data = fetch_query("2d_science_patterns_to_patents")
    if data and data.get("results"):
        df = pd.DataFrame(data["results"])
        fig = px.bar(
            df.sort_values("patent_conversion_ratio", ascending=True).head(25),
            x="patent_conversion_ratio", y="concept", orientation="h",
            color="citing_patents",
            title="Concepts menant le plus souvent à des brevets citants",
            labels={"patent_conversion_ratio":"Ratio brevet / article", "concept":"Concept", "citing_patents":"Brevets citants"},
            hover_data={"level": True, "articles": True, "citing_patents": True, "patent_conversion_ratio": ':.5f'},
            color_continuous_scale=["#1e1e2e", "#ff8c42", "#ff4444"],
        )
        fig.update_coloraxes(showscale=False)
        st.plotly_chart(sfig(fig), width="stretch")
        st.dataframe(
            df.rename(columns={"concept":"Concept","level":"Niveau","articles":"Articles","citing_patents":"Brevets citants","patent_conversion_ratio":"Ratio brevet / article"}),
            hide_index=True, width="stretch"
        )
    else:
        st.info("Aucun pattern science → brevet suffisamment robuste n'a été détecté dans le périmètre retenu.")

def render_jumping_local():
    st.warning(
        "**Vue exploratoire — approximation locale de trajectoires de type jumping.** "
        "La rareté de cooccurrence de paires de concepts constitue une approximation locale. "
        "Elle ne constitue pas une détection robuste de jumping à l'échelle du graphe."
    )
    st.caption(
        "Pour une institution choisie, affiche les paires de concepts co-présentes "
        "dans ses articles depuis 2018 avec une cooccurrence faible (≤ 3). "
        "Approximation de recombinaisons rares de connaissances."
    )

    # Récupérer la liste des institutions candidates (réutilise transfer_candidates)
    candidates = api_get("/entities/institutions/transfer_candidates") or {}
    options = [r["institution"] for r in candidates.get("results", []) if r.get("institution")]

    if not options:
        st.info("Aucune institution candidate disponible.")
        return

    default_idx = options.index("Politecnico di Milano") if "Politecnico di Milano" in options else 0
    institution_name = st.selectbox(
        "Institution à analyser",
        options=options,
        index=default_idx,
        key="jumping_institution_name",
    )

    max_cooc = st.slider("Cooccurrence maximale", min_value=1, max_value=5, value=3, key="jumping_max_cooc")

    data = api_get_with_params("/analysis/jumping/local", {"institution_name": institution_name})

    if not data or not data.get("results"):
        st.info("Aucune paire rare de concepts trouvée pour cette institution.")
        return

    df = pd.DataFrame(data["results"])
    df = df[df["cooccurrence"] <= max_cooc].sort_values("cooccurrence")

    if df.empty:
        st.info(f"Aucune paire avec cooccurrence ≤ {max_cooc}.")
        return

    df["pair"] = df["concept_1"] + "  ×  " + df["concept_2"]
    df_plot = df.head(15)

    fig = px.bar(
        df_plot,
        x="cooccurrence",
        y="pair",
        orientation="h",
        color="cooccurrence",
        color_continuous_scale=["#ff4444", "#ff8c42", "#ffd166"],
        title=f"[Exploratoire] Paires rares de concepts — {institution_name}",
        labels={"cooccurrence": "Cooccurrence", "pair": "Paire de concepts"},
    )
    fig.update_coloraxes(showscale=False)
    st.plotly_chart(sfig(fig), width="stretch")
    st.dataframe(
        df[["concept_1", "concept_2", "cooccurrence"]].rename(columns={
            "concept_1": "Concept 1", "concept_2": "Concept 2", "cooccurrence": "Cooccurrence"
        }),
        hide_index=True, width="stretch"
    )
    st.caption(
        "Légende mémoire : la figure présente des paires rares de concepts co-présentes "
        f"dans les articles publiés par {institution_name} depuis 2018. "
        "La rareté de cooccurrence constitue une approximation locale de trajectoires de type jumping."
    )

def render_2e():
    st.warning(
        "**Vue exploratoire — granularité conceptuelle institutionnelle.** "
        "Cette lecture mesure la part de concepts fins (niveaux 3 à 5) dans la production d'une institution. "
        "Elle renseigne sur une propriété de granularité thématique, et non sur une radicalité au sens digging / bridging / jumping. "
        "Les indices présentés ici ne constituent pas des résultats stabilisés. "
        "La lecture par recombinaison de paires de concepts (voir question 2d) est plus robuste pour approcher ces logiques."
    )
    st.caption(
        "[Piste exploratoire] Les concepts larges (niveaux 0 à 2) et fins (niveaux 3 à 5) sont distingués par institution. "
        "Le fine_share mesure la proportion de concepts fins dans la production scientifique. "
        "Cette vue est conservée à titre exploratoire. Elle ne structure pas les résultats principaux du prototype."
    )
    data = fetch_query("2e_incremental_vs_radical")
    if data and data.get("results"):
        df = pd.DataFrame(data["results"])
        fig = px.scatter(
            df, x="incrementality_index", y="radicality_index",
            color="innovation_profile", size="fine_articles", hover_name="institution",
            title="[Exploratoire] Granularité conceptuelle institutionnelle — proxy fine_share",
            labels={"incrementality_index":"Indice d'incrémentalité (proxy)", "radicality_index":"Indice de radicalité (proxy)", "innovation_profile":"Profil"},
            color_discrete_map={"incremental":"#118ab2", "radical":"#ff4444"},
            hover_data={"country": True, "broad_articles": True, "fine_articles": True, "n_patents": True, "n_startups": True, "fine_share": ':.4f', "patents_per_100_articles": ':.4f', "startups_per_100_articles": ':.4f'}
        )
        st.plotly_chart(sfig(fig), width="stretch")
        st.dataframe(
            df.rename(columns={"institution":"Institution","country":"Pays","broad_articles":"Articles larges","fine_articles":"Articles fins","n_patents":"Brevets","n_startups":"Startups","fine_share":"Part fine (proxy granularité)","patents_per_100_articles":"Brevets / 100 articles","startups_per_100_articles":"Startups / 100 articles","radicality_index":"Indice de radicalité (proxy)","incrementality_index":"Indice d'incrémentalité (proxy)","innovation_profile":"Profil (exploratoire)"}),
            hide_index=True, width="stretch"
        )
    else:
        st.info("Aucune donnée disponible pour cette vue exploratoire.")

# ── Sidebar ────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## Projet Fil Rouge")
    st.markdown(
        "<span style='font-family:JetBrains Mono;font-size:0.7rem;color:#a0998a'>"
        "Veille deeptech v1.0</span>",
        unsafe_allow_html=True
    )
    st.markdown("---")

    health = api_get("/health")
    if health:
        if health.get("pipeline_running"):
            st.markdown("<span class='badge-warn'>⚙ Pipeline en cours</span>", unsafe_allow_html=True)
    else:
        st.markdown("<span class='badge-error'>API hors ligne</span>", unsafe_allow_html=True)

    st.markdown("---")

    section = st.radio(
        "Navigation",
        [
            "Vue d'ensemble",
            "Cartographier la connaissance scientifique",
            "De la science a la technologie",
            "De la technologie au marche",
            "Ecosystemes d'innovation et graphe multi-couches",
            "Detection de technologies emergentes et opportunites",
            "Qualite, gouvernance et limites de la connaissance",
            "Algorithmes GDS",
            "Pipeline",
        ],
        label_visibility="collapsed"
    )



# ══════════════════════════════════════════════════════════════════════════════
# PAGES
# ══════════════════════════════════════════════════════════════════════════════

if section == "Vue d'ensemble":
    st.markdown("# Projet Fil Rouge")
    st.markdown("---")

    nd = fetch_query("stats_overview")
    rd = fetch_query("stats_relations")

    def fmt(n):
        """Formatte un grand nombre avec espaces pour milliers."""
        return f"{int(n):,}".replace(",", " ")

    if nd and nd.get("results"):
        df_n  = pd.DataFrame(nd["results"])
        total = df_n["count"].sum()
        # Ligne 1 : total + 4 premiers types de nœuds
        row1 = st.columns(5)
        row1[0].metric("NŒUDS TOTAL", fmt(total))
        for i, row in df_n.iloc[:4].iterrows():
            row1[i+1].metric(row["label"].upper(), fmt(row["count"]))
        st.markdown("")
        # Ligne 2 : types de nœuds restants
        remaining = df_n.iloc[4:].reset_index(drop=True)
        if not remaining.empty:
            row2 = st.columns(len(remaining))
            for i, row in remaining.iterrows():
                row2[i].metric(row["label"].upper(), fmt(row["count"]))

    st.markdown("")
    if rd and rd.get("results"):
        df_r  = pd.DataFrame(rd["results"])
        total_r = df_r["count"].sum()
        c1, c2 = st.columns([1, 2])
        with c1:
            st.metric("RELATIONS TOTAL", fmt(total_r))
            st.markdown("")
            st.caption("Nombre de liens entre entités dans le graphe, par type de relation.")
            st.dataframe(
                df_r.rename(columns={"type":"Relation","count":"Nombre"}),
                hide_index=True, width="stretch"
            )
        with c2:
            fig = px.bar(
                df_r.sort_values("count", ascending=True),
                x="count", y="type", orientation="h",
                title="Volumétrie des relations du graphe",
                color="count", color_continuous_scale=["#1e1e2e","#ff4444"],
            )
            fig.update_coloraxes(showscale=False)
            st.plotly_chart(sfig(fig), width="stretch")

# ── Cartographier la connaissance scientifique ────────────────────────────────

elif section == "Cartographier la connaissance scientifique":
    st.markdown("# Cartographier la connaissance scientifique")
    st.markdown("---")

    tab_a, tab_b, tab_c = st.tabs(["a", "b", "c"])

    with tab_a:
        q("Quels laboratoires ou institutions produisent le plus de connaissance dans les principaux domaines IA/deeptech ?")
        render_1a()

    with tab_b:
        q("Quels champs disciplinaires, laboratoires ou equipes jouent un role de \"bridge\" "
          "entre plusieurs domaines scientifiques ?")
        st.caption(
            "Cette question etudiait initialement un role de pont entre domaines via une mesure de centralite intermediaire "
            "de type Betweenness. Dans la configuration locale actuelle, ce calcul est desactive afin d'eviter les timeouts "
            "et les plantages memoire sur la projection multiplex globale."
        )
        gds_info = api_get("/gds/info") or {}
        detail = gds_info.get("description")
        na(
            detail
            or "Betweenness Centrality a ete testee mais reste desactivee localement. Le calcul depasse les ressources disponibles sur la machine actuelle. "
               "Le POC privilegie donc des algorithmes plus stables comme PageRank et Louvain."
        )
        st.info(
            "Interpretation recommandee : conserver cette question comme piste d'analyse pour une execution sur une infrastructure plus puissante, "
            "sans faire croire qu'un resultat robuste est disponible dans cette version locale."
        )

    with tab_c:
        q("Quelles zones du graphe scientifique presentent une forte croissance recente ?")
        st.caption("Compare le volume de publications avant et après 2022 par concept OpenAlex. Le ratio mesure l'accélération relative — un ratio > 1 signifie une forte croissance récente.")
        data = fetch_query("1c_growing_concepts")
        if data and data.get("results"):
            df = pd.DataFrame(data["results"])
            fig = px.scatter(
                df, x="older", y="recent", size="recent", color="growth_ratio",
                hover_name="concept",
                title="Croissance des concepts scientifiques (2022+)",
                labels={"older":"Publications avant 2022","recent":"Publications 2022+","growth_ratio":"Ratio de croissance"},
                color_continuous_scale=["#1e1e2e","#ff8c42","#ff4444"],
            )
            st.plotly_chart(sfig(fig), width="stretch")
            st.dataframe(
                df.rename(columns={"concept":"Concept","recent":"2022+",
                                   "older":"Avant 2022","growth_ratio":"Ratio de croissance"}),
                hide_index=True, width="stretch"
            )
        else:
            na("Cette analyse nécessite une couverture complète des citations NPL (Non-Patent Literature) dans les brevets OPS. Notre corpus ne contient que 363 relations CITES_NPL, ce qui est insuffisant pour produire des résultats représentatifs. Cette question reste ouverte pour une version enrichie du POC.")

# ── De la science a la technologie ────────────────────────────────────────────

elif section == "De la science a la technologie":
    st.markdown("# De la science a la technologie")
    st.markdown("---")

    tab_a, tab_b, tab_c, tab_d, tab_e = st.tabs(["a","b","c","d","e"])

    with tab_a:
        q("Quelles trajectoires scientifiques ou quels domaines semblent le plus souvent se transformer en innovations brevetées ?")
        render_2a()

    with tab_b:
        q("Quels laboratoires ou equipes voient leurs travaux le plus frequemment "
          "cites dans des brevets ?")
        st.caption(
            "Axe X : nombre d'articles académiques cités dans au moins un brevet (via la relation CITES_NPL). "
            "Axe Y : nombre de brevets citants. Une institution en haut à droite produit une recherche très mobilisée par l'industrie."
        )
        data = fetch_query("2b_labs_cited_in_patents")
        if data and data.get("results"):
            df = pd.DataFrame(data["results"])
            fig = px.scatter(
                df, x="cited_articles", y="patent_citations",
                size="patent_citations", color="country", hover_name="institution",
                title="Articles académiques cités dans des brevets — par institution",
                labels={"cited_articles":"Articles cités en NPL","patent_citations":"Brevets citants"},
            )
            st.plotly_chart(sfig(fig), width="stretch")
            st.dataframe(df, hide_index=True, width="stretch")

    with tab_c:
        q("Quelles zones du graphe scientifique sont tres productives "
          "mais peu reliees aux brevets ?")
        st.caption(
            "Institutions avec un fort volume de publications OpenAlex mais sans aucune citation dans les brevets OPS. "
            "Ce sont des zones à fort potentiel de valorisation non réalisée."
        )
        data = fetch_query("2c_productive_not_cited")
        if data and data.get("results"):
            df = pd.DataFrame(data["results"])
            fig = px.bar(
                df.head(20).sort_values("total_articles", ascending=True),
                x="total_articles", y="institution", orientation="h", color="country",
                title="Top 20 institutions : fort volume articles, aucune citation brevet",
                labels={"total_articles":"Articles","institution":"Institution"},
            )
            st.plotly_chart(sfig(fig), width="stretch")
            st.dataframe(df, hide_index=True, width="stretch")

    with tab_d:
        q("Peut-on identifier des \"trajectoires scientifiques\" typiques qui mènent plus souvent "
          "à des innovations brevetées (patterns de combinaisons de concepts, comme "
          "digging/bridging/jumping) ?")

        subtab_global, subtab_jumping = st.tabs([
            "Vue globale — patterns science → brevet",
            "Vue locale — paires rares par institution [exploratoire]"
        ])

        with subtab_global:
            render_2d()

        with subtab_jumping:
            render_jumping_local()

    with tab_e:
        q("[Exploratoire] Quels profils de granularité conceptuelle observe-t-on selon les institutions ? "
          "Cette vue approche la question de la recombinaison de connaissances à partir du fine_share. "
          "Elle ne constitue pas une mesure robuste de radicalité ou d'incrémentalité.")
        render_2e()

# ── De la technologie au marche ───────────────────────────────────────────────

elif section == "De la technologie au marche":
    st.markdown("# De la technologie au marche : transfert et commercialisation")
    st.markdown("---")

    coverage = api_get("/market/coverage") or {}
    if coverage:
        st.info(
            f"Couverture du bloc marché : {coverage.get('total_startups', 0)} startups au total dans le corpus DTF, "
            f"dont {coverage.get('startups_with_institution', 0)} reliées à une institution par SPINOUT_OF et "
            f"{coverage.get('startups_without_institution', 0)} sans lien institutionnel explicite. "
            f"Parmi ces dernières, {coverage.get('startups_without_institution_but_funded', 0)} sont néanmoins reliées à au moins un investisseur."
        )

    subsection = st.radio(
        "Sous-question",
        ["a", "b", "c", "d", "e"],
        horizontal=True,
        key="section_3_subquestion",
        label_visibility="collapsed",
    )

    if subsection == "a":
        q("Quelles technologies ou familles de connaissances sont le plus fortement mobilisées par les startups reliées à une institution ?")
        render_3a()

    elif subsection == "b":
        q("Quelles inventions restent \"bloquees\" au stade brevet "
          "malgre une forte intensite scientifique ?")
        st.caption(
            "Institutions ayant déposé plus de 5 brevets mais sans aucune startup reliée à une institution dans le graphe. "
            "Ce sont des candidats prioritaires pour des politiques de transfert technologique. "
            "Critère : relation FILED (brevet) présente, relation SPINOUT_OF absente."
        )
        data = fetch_query("3b_blocked_patents")
        if data and data.get("results"):
            df = pd.DataFrame(data["results"])
            df_disp = df.rename(columns={
                "institution": "Institution",
                "country": "Pays",
                "patents_filed": "Brevets déposés",
                "patents_with_npl": "Brevets avec citation NPL",
                "pct_patents_with_npl": "% brevets avec NPL",
            })
            fig = px.bar(
                df.sort_values("patents_filed", ascending=True).head(20),
                x="patents_filed", y="institution", orientation="h", color="country",
                title="Top 20 institutions — fort portefeuille brevets, aucune startup reliée",
                labels={"patents_filed": "Brevets déposés", "institution": "Institution", "country": "Pays"},
                color_discrete_sequence=px.colors.qualitative.Set2,
            )
            st.plotly_chart(sfig(fig), width="stretch")
            st.dataframe(df_disp, hide_index=True, width="stretch")

    elif subsection == "c":
        q("Quels acteurs reussissent le mieux le passage invention "
          "vers innovation commercialisable ?")
        st.caption(
            "Indicateur simple de conversion invention → marché : on observe ici le ratio startups / (brevets + 1), sous condition d'une activité scientifique minimale. "
            "Il s'agit d'une mesure institutionnelle simple, pas d'un indicateur exhaustif du transfert."
        )
        data = fetch_query("3c_best_transfer_actors")
        if data and data.get("results"):
            df = pd.DataFrame(data["results"])
            fig = px.scatter(
                df, x="n_patents", y="n_startups",
                hover_name="institution", color="transfer_score", size="n_articles",
                title="Institutions : brevets, startups liées et score de transfert",
                labels={"n_patents": "Brevets déposés", "n_startups": "Startups liées", "transfer_score": "Score de transfert"},
                color_continuous_scale=["#1e1e2e", "#ff8c42", "#ff4444"],
            )
            fig.update_coloraxes(showscale=False)
            st.plotly_chart(sfig(fig), width="stretch")
            df_disp = df.rename(columns={
                "institution": "Institution", "country": "Pays",
                "n_articles": "Articles", "n_patents": "Brevets",
                "n_startups": "Startups liées", "transfer_score": "Score de transfert",
            })
            st.dataframe(df_disp, hide_index=True, width="stretch")
        else:
            st.info("Aucun résultat disponible pour cette requête.")

    elif subsection == "d":
        q("Quels types de configurations institutionnelles et relationnelles "
          "semblent correles a une meilleure performance de transfert technologique ?")
        st.caption(
            "Corrélation entre le profil réseau d'une institution (publications + brevets + projets EU + startups reliées) "
            "et son Transfer Ratio (spinoffs / brevets). Plus le profil est complet, plus le transfert est efficace."
        )
        data = fetch_query("3d_network_transfer_correlation")
        if data and data.get("results"):
            df = pd.DataFrame(data["results"])
            fig = px.scatter(
                df, x="patents", y="spinoffs",
                color="network_profile", size="transfer_ratio",
                hover_name="institution",
                title="Profil réseau vs performance de transfert",
                labels={"patents": "Brevets déposés", "spinoffs": "Spinoffs créées",
                        "network_profile": "Profil réseau"},
                color_discrete_map={
                    "Écosystème complet (4 couches)":  "#06d6a0",
                    "Écosystème partiel (3 couches)":  "#ffd166",
                    "Acteur spécialisé (2 couches)":   "#ff8c42",
                },
            )
            st.plotly_chart(sfig(fig), width="stretch")
            st.dataframe(
                df.rename(columns={
                    "institution": "Institution", "country": "Pays",
                    "articles": "Articles", "patents": "Brevets",
                    "spinoffs": "Spinoffs", "projets_eu": "Projets EU",
                    "transfer_ratio": "Transfer Ratio",
                    "network_profile": "Profil réseau",
                }),
                hide_index=True, width="stretch"
            )
        else:
            na("Cette analyse nécessite une couverture complète des citations NPL (Non-Patent Literature) dans les brevets OPS. Notre corpus ne contient que 363 relations CITES_NPL, ce qui est insuffisant pour produire des résultats représentatifs. Cette question reste ouverte pour une version enrichie du POC.")

    elif subsection == "e":
        q("Peut-on identifier des \"valleys of death\" typiques en suivant les chaines : "
          "publication, brevet, startup, financement ?")
        st.caption(
            "La valley of death est approchée ici par la distribution des startups liées par stade de développement. "
            "Un poids important des stades Founding et Early Growth signale des trajectoires encore fragiles ; une vue complémentaire par institution permet de repérer les concentrations au stade Founding."
        )
        data = fetch_query("3e_valley_of_death")
        if data and data.get("results"):
            df = pd.DataFrame(data["results"])
            # Stades réels dans les données DTF
            STAGE_ORDER  = ["Founding", "Early Growth", "Late Growth", "Acquired", "Closed"]
            STAGE_COLORS = {
                "Founding":     "#ff4444",   # rouge  — démarrage
                "Early Growth": "#ff8c42",   # orange — croissance précoce
                "Late Growth":  "#ffd166",   # jaune  — croissance avancée
                "Acquired":     "#06d6a0",   # vert   — rachat = succès
                "Closed":       "#6b7280",   # gris   — fermée = échec
            }
            # ── Vue globale : total spinoffs par stade ──────────────────────
            stage_counts = df.groupby("growth_stage")["n_startups"].sum().reset_index()
            stage_counts["growth_stage"] = pd.Categorical(
                stage_counts["growth_stage"], categories=STAGE_ORDER, ordered=True
            )
            stage_counts = stage_counts.sort_values("growth_stage")
            fig_global = px.bar(
                stage_counts, x="growth_stage", y="n_startups",
                color="growth_stage",
                title="Distribution des spinoffs par stade de développement",
                labels={"growth_stage": "Stade", "n_startups": "Nombre de startups liées"},
                color_discrete_map=STAGE_COLORS,
                category_orders={"growth_stage": STAGE_ORDER},
            )
            fig_global.update_layout(showlegend=False)
            fig_global.update_traces(texttemplate="%{y}", textposition="outside")
            st.plotly_chart(sfig(fig_global), width="stretch")
            st.caption(
                "**Où se situe la Valley of Death ?** Un pic sur *Founding* ou *Early Growth* "
                "révèle que les spinoffs ne franchissent pas le cap de la commercialisation. "
                "*Acquired* = rachat par un tiers (succès), *Late Growth* = croissance avancée, *Closed* = entreprise fermée (échec)."
            )
            # ── Vue par institution : top 20 ────────────────────────────────
            st.markdown("### Top 20 institutions — répartition des startups liées par stade")
            top_inst = (df.groupby("institution")["n_startups"].sum()
                          .nlargest(20).index.tolist())
            df_top = df[df["institution"].isin(top_inst)].copy()
            df_top["growth_stage"] = pd.Categorical(
                df_top["growth_stage"], categories=STAGE_ORDER, ordered=True
            )
            fig_inst = px.bar(
                df_top.sort_values("n_startups", ascending=True),
                x="n_startups", y="institution", color="growth_stage",
                orientation="h", barmode="stack",
                title="Startups liées par institution et par stade",
                labels={"n_startups": "Startups liées", "institution": "Institution", "growth_stage": "Stade"},
                color_discrete_map=STAGE_COLORS,
                category_orders={"growth_stage": STAGE_ORDER},
            )
            st.plotly_chart(sfig(fig_inst), width="stretch")
            founding_data = api_get("/analysis/3e/founding_institutions") or {}
            founding_rows = founding_data.get("results", [])
            if founding_rows:
                st.markdown("### Institutions concentrant le plus de startups au stade Founding")
                df_founding = pd.DataFrame(founding_rows)
                fig_founding = px.bar(
                    df_founding.sort_values("n_startups_founding", ascending=True),
                    x="n_startups_founding", y="institution", orientation="h", color="country",
                    title="Top institutions — startups au stade Founding",
                    labels={"n_startups_founding": "Startups en Founding", "institution": "Institution", "country": "Pays"},
                )
                st.plotly_chart(sfig(fig_founding), width="stretch")
            st.dataframe(
                df.rename(columns={"growth_stage":"Stade","institution":"Institution",
                                   "country":"Pays","n_startups":"Startups liées"}),
                hide_index=True, width="stretch"
            )
        else:
            st.info("Aucune startup liée à une institution avec growth_stage disponible dans le graphe.")

# ── Ecosystemes d'innovation et graphe multi-couches ──────────────────────────

elif section == "Ecosystemes d'innovation et graphe multi-couches":
    st.markdown("# Ecosystemes d'innovation et graphe multi-couches")
    st.markdown("---")

    tab_a, tab_b, tab_c = st.tabs(["a","b","c"])

    with tab_a:
        q("Quels acteurs occupent une position centrale lorsqu'on considère simultanément publications, brevets, projets et startups reliées ?")
        render_4a()

    with tab_b:
        q("Comment les flux de connaissance circulent-ils entre les couches "
          "(ex. Labos, brevets, startups, investisseurs) et ou observe-t-on des ruptures ?")
        st.caption(
            "Analyse sur le top-500 des institutions par volume de publications. "
            "Les types de flux sont les suivants : "
            "« pipeline complet » = institution présente dans les quatre dimensions (recherche, technologie, marché, investissement) ; "
            "« rupture entre recherche et technologie » = brevets absents malgré une activité scientifique ; "
            "« rupture entre technologie et marché » = startups absentes malgré un portefeuille brevets ; "
            "« rupture entre marché et investissement » = investisseurs absents malgré l'existence de startups liées."
        )
        data = fetch_query("4b_flow_between_layers")
        if data and data.get("results"):
            df = pd.DataFrame(data["results"])
            # Harmoniser le terme : spinout → spinoff dans l'affichage
            if "spinouts" in df.columns:
                df = df.rename(columns={"spinouts": "spinoffs"})
            bc = df["bottleneck"].value_counts().reset_index()
            bc.columns = ["bottleneck","count"]
            c1, c2 = st.columns(2)
            with c1:
                st.caption("Répartition parmi le top-500 institutions par volume de publications.")
                fig = px.pie(
                    bc, values="count", names="bottleneck",
                    title="Ruptures de flux — top 500 institutions",
                    color_discrete_sequence=["#06d6a0","#ffd166","#ff8c42","#ff4444"],
                    hole=0.45,
                )
                st.plotly_chart(sfig(fig), width="stretch")
            with c2:
                comp = df[df["bottleneck"] == "pipeline complet"].head(15)
                if not comp.empty:
                    fig2 = px.bar(
                        comp.sort_values("articles", ascending=True),
                        x="articles", y="institution", orientation="h",
                        title="Institutions avec pipeline complet R→T→M→I (top 15)",
                        color="spinoffs",
                        color_continuous_scale=["#1e1e2e","#06d6a0"],
                    )
                    fig2.update_coloraxes(showscale=False)
                    st.plotly_chart(sfig(fig2), width="stretch")
            sel = st.selectbox(
                "Filtrer par type de rupture",
                options=["Tous"] + sorted(df["bottleneck"].unique().tolist())
            )
            df_show = df if sel == "Tous" else df[df["bottleneck"] == sel]
            # Expliquer les colonnes dans le tableau
            col_rename_4b = {
                "institution": "Institution", "country": "Pays",
                "articles": "Articles OpenAlex", "patents": "Brevets OPS",
                "spinoffs": "Startups liées (DTF)", "investors": "Investisseurs",
                "projects": "Projets EU (CORDIS)", "bottleneck": "Type de flux",
            }
            st.dataframe(
                df_show.rename(columns=col_rename_4b),
                hide_index=True, width="stretch"
            )

    with tab_c:
        q("Quels types de relations "
          "caracterisent les ecosystemes les plus innovants ?")
        st.caption(
            "Classement des institutions selon leur nombre de types de relations actives dans le graphe multiplex. "
            "Le nombre de couches observables dépend du chargement effectif du graphe ; la couche projets peut être absente si aucun projet n'est importé."
        )
        data = fetch_query("4c_relation_types_innovation")
        if data and data.get("results"):
            df = pd.DataFrame(data["results"])
            eco_counts = df.groupby("ecosystem_type").size().reset_index(name="count")
            col1, col2 = st.columns([1, 2])
            with col1:
                fig_counts = px.bar(
                    eco_counts.sort_values("count", ascending=True),
                    x="count", y="ecosystem_type", orientation="h",
                    title="Répartition des types d'écosystèmes (toutes institutions renvoyées)",
                    color="ecosystem_type",
                    color_discrete_map={
                        "Écosystème complet (4 couches)": "#06d6a0",
                        "Écosystème complet (3 couches observées)": "#06d6a0",
                        "Écosystème partiel (3 couches)": "#ffd166",
                        "Acteur spécialisé (2 couches)":  "#ff8c42",
                    },
                )
                fig_counts.update_layout(showlegend=False)
                st.plotly_chart(sfig(fig_counts), width="stretch")
            with col2:
                top_complet = df[df["ecosystem_type"].str.contains("Écosystème complet", na=False)].head(15)
                if not top_complet.empty:
                    fig_bar = px.bar(
                        top_complet.sort_values("publications", ascending=True),
                        x="publications", y="institution", orientation="h",
                        color="country",
                        title="Top 15 — Écosystèmes complets",
                        labels={"publications": "Articles", "institution": "Institution"},
                    )
                    st.plotly_chart(sfig(fig_bar), width="stretch")
                else:
                    st.info("Aucun écosystème complet ne ressort dans le périmètre actuellement observé.")
            st.dataframe(
                df.rename(columns={
                    "institution": "Institution", "country": "Pays",
                    "publications": "Articles", "brevets": "Brevets",
                    "spinoffs": "Spinoffs", "projets_eu": "Projets EU",
                    "n_relation_types": "Nb couches actives",
                    "max_relation_types": "Nb couches observables",
                    "ecosystem_type": "Type d'écosystème",
                }),
                hide_index=True, width="stretch"
            )
        else:
            na("Cette analyse nécessite une couverture complète des citations NPL (Non-Patent Literature) dans les brevets OPS. Notre corpus ne contient que 363 relations CITES_NPL, ce qui est insuffisant pour produire des résultats représentatifs. Cette question reste ouverte pour une version enrichie du POC.")

# ── Detection de technologies emergentes et opportunites ──────────────────────

elif section == "Detection de technologies emergentes et opportunites":
    st.markdown("# Detection de technologies emergentes et opportunites")
    st.markdown("---")

    tab_a, tab_b, tab_c = st.tabs(["a","b","c"])

    with tab_a:
        q("Quelles technologies montrent un signal recent d'emergence ou d'acceleration cote startups et investisseurs ?")
        render_5a()

    with tab_b:
        q("Quelles technologies sont fortement adoptees par des startups "
          "mais encore peu visibles dans la litterature academique ?")
        render_5b()

    with tab_c:
        q("Quelles thematiques scientifiques sont tres actives dans la recherche mais "
          "encore peu exploitees par les startups et les marches "
          "(potentiel d'opportunites non realisees) ?")

        render_5c()

# ── Qualite, gouvernance et limites de la connaissance ────────────────────────

elif section == "Qualite, gouvernance et limites de la connaissance":
    st.markdown("# Qualite, gouvernance et limites de la connaissance")
    st.markdown("---")

    tab_a, tab_b, tab_c, tab_d = st.tabs(["a", "b", "c", "d"])

    with tab_a:
        q("Quels sont les principaux angles morts du prototype en matiere de couverture, de completude et d'interpretation ?")
        st.info(
            "Cette section rassemble les limites structurelles du prototype plutot qu'une nouvelle question metier. "
            "Le point le plus important est que la couche Projets EU est actuellement vide dans le graphe charge, "
            "ce qui limite les lectures veritablement multi-couches. Les liens science → technologie via CITES_NPL "
            "restent egalement sous-representes, et une partie des fusions de personnes demande encore une validation manuelle."
        )

        lim_df = pd.DataFrame([
            {
                "Limite": "CITES_NPL",
                "Etat actuel": "couverture partielle",
                "Impact": "la conversion science → brevet est sous-observee",
            },
            {
                "Limite": "Fusion Person",
                "Etat actuel": "une partie des personnes est needs_review",
                "Impact": "certaines analyses individuelles restent exploratoires",
            },
            {
                "Limite": "Marche startups",
                "Etat actuel": "startups majoritairement via SPINOUT_OF",
                "Impact": "le transfert institutionnel est mieux capte que l'ensemble du marche",
            },
        ])

        st.dataframe(lim_df, hide_index=True, width="stretch")

    with tab_b:
        q("Dans quelles zones du KG observe-t-on le plus de contradictions, d'ambiguites "
          "ou de doublons (signe de problemes de fusion / alignement) ?")
        data = fetch_query("6b_data_quality")
        if data and data.get("results"):
            row = pd.DataFrame(data["results"]).iloc[0]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Personnes total",  f"{int(row.get('total_persons',0)):,}")
            c2.metric("A valider",        f"{int(row.get('needs_review',0)):,}")
            c3.metric("% a valider",      f"{row.get('pct_review',0):.1f}%")
            c4.metric("Avec ORCID",       f"{row.get('pct_orcid',0):.1f}%")
            st.markdown("")
            fig = go.Figure(go.Pie(
                labels=["Avec ORCID (fiable)","Fusions par nom (a valider)","Autres"],
                values=[
                    row.get("with_orcid",0),
                    row.get("needs_review",0),
                    max(0, row.get("total_persons",0)
                           - row.get("with_orcid",0)
                           - row.get("needs_review",0))
                ],
                hole=0.45,
                marker_colors=["#06d6a0","#ff4444","#1e1e2e"],
            ))
            fig.update_layout(
                title="Qualite des fusions Person",
                **{k:v for k,v in PLOT_THEME.items() if k not in ("xaxis","yaxis")},
            )
            st.plotly_chart(fig, width="stretch")

    with tab_c:
        q("Comment peut-on tracer la provenance des connaissances "
          "(texte source, LLM, regle, expert) pour evaluer la fiabilite des liens du graphe ?")
        data = fetch_query("6c_provenance")
        if data and data.get("results"):
            df = pd.DataFrame(data["results"])
            fig = px.bar(
                df, x="rel_type", y="n", color="method", barmode="stack",
                title="Provenance des liens par type de relation et methode de matching",
                labels={"rel_type":"Relation","n":"Nombre de liens","method":"Methode"},
            )
            st.plotly_chart(sfig(fig), width="stretch")
            st.dataframe(df, hide_index=True, width="stretch")

    with tab_d:
        q("Quels scenarios d'usage de l'outil de veille sont reellement soutenables "
          "(vu les donnees disponibles, la qualite du KG et les limites des LLM), "
          "et lesquels restent speculatifs ?")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("#### Scenarios soutenables")
            st.markdown("""
- Cartographie de la production scientifique par institution et domaine
- Identification des laboratoires actifs sur les brevets IA (OPS + CITES_NPL)
- Detection des spinoffs et trajectoires institution vers startup (DTF, France)
- Analyse des profils d'innovation incrementale vs radicale par pays
- Mesure de la valley of death brevet (delai app_date vers pub_date)
- Centralite multiplex des acteurs (PageRank, Betweenness sur graphe complet)
            """)
        with c2:
            st.markdown("#### Scenarios speculatifs")
            st.markdown("""
- Analyse des trajectoires digging/bridging/jumping (Node Similarity non calcule)
- Corrélation entre structure institutionnelle observée et performance de transfert (à interpréter prudemment)
- Couverture internationale startups limitee (DTF = France principalement)
- Qualite des fusions Person par nom : fraction a valider manuellement
- Identification de concepts nouveaux par LLM sans validation expert
            """)

# ── Algorithmes GDS ────────────────────────────────────────────────────────────

elif section == "Algorithmes GDS":
    st.markdown("# Algorithmes Graph Data Science — Projection multiplex globale")
    st.markdown(
        "<p style='color:#a0998a;font-size:0.9rem;margin-top:-0.8rem'>"
        "Dans cette version du prototype, PageRank et Louvain sont calculés sur une unique projection multiplex globale du graphe Neo4j. "
        "Les résultats sont filtrés sur les nœuds Institution. "
        "Ces métriques complètent les requêtes relationnelles directes ; elles ne reposent pas sur des projections institutionnelles séparées par couche. "
        "Betweenness Centrality a été testée mais reste désactivée dans la configuration locale, en raison de contraintes mémoire et de puissance de calcul.</p>",
        unsafe_allow_html=True
    )

    gds_info = api_get("/gds/info") or {}
    cache_info = api_get("/gds/cache") or {}
    cached = cache_info.get("cached_algos", [])

    meta_cols = st.columns([2, 2, 3])
    with meta_cols[0]:
        st.markdown(f"**Projection GDS**  \n`{gds_info.get('projection', 'filrouge_multiplex')}`")
    with meta_cols[1]:
        st.markdown(f"**Portée**  \n{gds_info.get('scope', 'global_institutions')}")
    with meta_cols[2]:
        rels = gds_info.get('relationship_types', [])
        st.markdown("**Relations intégrées**  \n" + ", ".join(f"`{r}`" for r in rels))

    if cached:
        details = cache_info.get("details", {})
        cols_c = st.columns(len(cached))
        for i, algo in enumerate(cached):
            d = details.get(algo, {})
            cols_c[i].markdown(
                f"<span class='badge-ok'>✓ {algo}</span><br>"
                f"<span style='font-family:JetBrains Mono;font-size:0.65rem;color:#3e3e4e'>"
                f"{str(d.get('computed_at',''))[:16]}</span>",
                unsafe_allow_html=True,
            )
    else:
        st.markdown(
            "<span class='badge-warn'>Aucun algorithme en cache — lancez un calcul ci-dessous</span>",
            unsafe_allow_html=True,
        )

    st.markdown("---")

    def render_global_scores(rows: list[dict], title: str, score_label: str = "Score"):
        if not rows:
            st.info("Aucun résultat disponible.")
            return
        df = pd.DataFrame(rows)
        fig = px.bar(
            df.head(25).sort_values("score", ascending=True),
            x="score",
            y="name",
            orientation="h",
            color="country",
            title=title,
            labels={"score": score_label, "name": "Institution", "country": "Pays"},
            color_discrete_sequence=px.colors.qualitative.Set2,
        )
        st.plotly_chart(sfig(fig), width="stretch")
        st.dataframe(df, hide_index=True, width="stretch")

    def render_louvain_communities(communities: list[dict]):
        if not communities:
            st.info("Aucune communauté détectée.")
            return
        st.markdown(f"**{len(communities)} communautés détectées**")
        for i in range(0, min(len(communities), 9), 3):
            cols = st.columns(3)
            for j, comm in enumerate(communities[i:i+3]):
                with cols[j]:
                    st.markdown(
                        f"**Communauté {comm['community_id']}** "
                        f"<span class='badge-warn'>{comm['size']} membres</span>",
                        unsafe_allow_html=True,
                    )
                    st.dataframe(pd.DataFrame(comm["members"]), hide_index=True, height=140)

        if st.button("Visualiser les principales communautés", key="net_global_louvain"):
            net = Network(height="520px", width="100%", bgcolor="#0a0a0f", font_color="#e8e4d9", notebook=False)
            net.barnes_hut(gravity=-8000, spring_length=200)
            pal_net = ["#ff4444", "#ff8c42", "#ffd166", "#06d6a0", "#118ab2"]
            for ci, comm in enumerate(communities[:5]):
                members = comm["members"][:12]
                for m in members:
                    net.add_node(
                        m["name"],
                        label=m["name"][:22],
                        color=pal_net[ci % len(pal_net)],
                        title=f"Pays: {m.get('country','?')} | Communauté {comm['community_id']}",
                        size=14,
                    )
                for a in range(len(members)):
                    for b in range(a + 1, min(a + 3, len(members))):
                        net.add_edge(members[a]["name"], members[b]["name"], color="#2e2e3e", width=1)
            with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as f:
                net.save_graph(f.name)
                html = Path(f.name).read_text()
            st.components.v1.html(html, height=540)

    tab1, tab2, tab3 = st.tabs(["PageRank", "Betweenness (désactivée)", "Louvain"])

    with tab1:
        st.markdown("## PageRank — Institutions les plus structurantes")
        st.caption(
            "PageRank est calculé sur la projection multiplex globale du graphe. "
            "Le score mesure l'influence relative des institutions dans la structure relationnelle complète du prototype."
        )
        force_pr = st.checkbox("Forcer le recalcul", key="pr_force")
        if st.button("Lancer PageRank", type="primary"):
            with st.spinner("Calcul de PageRank sur la projection multiplex globale..."):
                result = api_post("/gds/compute/pagerank", {"force_recompute": force_pr})
            if result:
                st.markdown(
                    f"<span class='badge-ok'>{'Depuis cache' if result.get('status') == 'cached' else 'Calculé'}</span>",
                    unsafe_allow_html=True,
                )
                st.rerun()

        if "pagerank" in cached:
            result = api_post("/gds/compute/pagerank", {"force_recompute": False})
            if result and result.get("data"):
                render_global_scores(result["data"], "PageRank — Projection multiplex globale", "Score PageRank")

    with tab2:
        st.markdown("## Betweenness Centrality — désactivée en local")
        st.caption(
            "Betweenness Centrality a été testée sur la projection multiplex globale, mais le calcul dépasse les ressources mémoire et la puissance de calcul disponibles dans la configuration locale actuelle. Cette limite est assumée dans le prototype."
        )
        st.warning(
            "Betweenness n'est pas exécutée dans l'interface locale. Les analyses GDS reposent ici sur PageRank et Louvain."
        )

    with tab3:
        st.markdown("## Louvain — Communautés institutionnelles")
        st.caption(
            "Louvain est exécuté sur la projection multiplex globale afin d'identifier des communautés d'institutions dans le graphe complet. "
            "Ces communautés doivent être interprétées comme des regroupements relationnels globaux, et non comme des clusters propres à une couche unique."
        )
        force_lv = st.checkbox("Forcer le recalcul", key="lv_force")
        if st.button("Lancer Louvain", type="primary"):
            with st.spinner("Détection de communautés sur la projection multiplex globale..."):
                result = api_post("/gds/compute/louvain", {"force_recompute": force_lv})
            if result:
                st.markdown(
                    f"<span class='badge-ok'>{'Depuis cache' if result.get('status') == 'cached' else 'Calculé'}</span>",
                    unsafe_allow_html=True,
                )
                st.rerun()

        if "louvain" in cached:
            result = api_post("/gds/compute/louvain", {"force_recompute": False})
            if result and result.get("data"):
                render_louvain_communities(result["data"])

# ── Pipeline ────────────────────────────────────────────────────────────────────

elif section == "Pipeline":
    st.markdown("# Pipeline")
    st.markdown("---")

    state   = api_get("/pipeline/status")
    running = state.get("running", False) if state else False

    c1, c2, c3 = st.columns(3)
    c1.metric("Derniere run", state.get("last_run","—") if state else "—")
    c2.markdown(
        f"<span class='{'badge-warn' if running else 'badge-ok'}'>"
        f"{'En cours d execution' if running else 'Inactif'}</span>",
        unsafe_allow_html=True
    )
    if state and state.get("cordis_hashes_count"):
        c3.metric("Fichiers CORDIS surveilles", state["cordis_hashes_count"])

    st.markdown("---")
    st.markdown("## Lancer le pipeline")
    col1, col2 = st.columns([2, 1])
    with col1:
        selected_sources = st.multiselect(
            "Sources a traiter (laisser vide pour un run incremental complet)",
            options=["dtf","dtf_entreprises","ror","dtf_publications",
                     "openalex","ops","ops_citations","cordis","silver","neo4j"],
        )
        force_rebuild = st.checkbox(
            "Force rebuild complet",
            help="Ignore les diffs et checksums. Peut durer plusieurs heures."
        )
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button(
            "Lancer le pipeline" if not running else "Pipeline en cours...",
            disabled=running, type="primary"
        ):
            result = api_post("/pipeline/run", {
                "sources": selected_sources or None,
                "force":   force_rebuild,
            })
            if result:
                st.success(f"Pipeline demarre")
                time.sleep(1)
                st.rerun()

    st.markdown("---")
    st.markdown("## Logs")
    auto_refresh = st.checkbox("Rafraichissement automatique (5s)", value=running)
    logs_data = api_get("/pipeline/logs")
    if logs_data:
        logs = logs_data.get("logs", [])
        st.caption(f"{logs_data.get('total',0)} lignes au total")
        if logs:
            st.markdown(
                "<div class='log-box'>" + "<br>".join(
                    f"<span style='color:#4ade80'>{l}</span>"   if any(x in l for x in ["OK","succes","termine"]) else
                    f"<span style='color:#f87171'>{l}</span>"   if any(x in l for x in ["erreur","Erreur","error","KO"]) else
                    f"<span style='color:#6ee7b7'>{l}</span>"
                    for l in logs[-80:]
                ) + "</div>",
                unsafe_allow_html=True
            )
        else:
            st.info("Aucun log disponible.")
    if auto_refresh:
        time.sleep(5)
        st.rerun()

    st.markdown("---")
    st.markdown("## Detail par source")
    if state and state.get("sources"):
        st.dataframe(
            pd.DataFrame([
                {"Source": s,
                 "Derniere run": i.get("last_run","—"),
                 "Statut": "ok" if i.get("status")=="ok" else "error",
                 "Ignoree": "oui" if i.get("skipped") else "non"}
                for s, i in state["sources"].items()
            ]),
            hide_index=True, width="stretch"
        )


