"""Shared visual styling for the two existing Streamlit pages."""

from __future__ import annotations

from base64 import b64encode
import streamlit as st
from html import escape


def apply_app_theme() -> None:
    st.html(
        """
        <style>
        :root {
            --city-green: #075b32;
            --city-green-dark: #064426;
            --city-green-bright: #16864d;
            --city-green-soft: #e8f3eb;
            --city-ink: #18211b;
            --city-muted: #69756d;
            --city-line: #e3e9e4;
            --city-paper: #ffffff;
            --city-page: #f5f8f6;
        }
        [data-testid="stAppViewContainer"] {
            background: radial-gradient(ellipse at 82% 2%,rgba(212,232,218,.52),transparent 30%),var(--city-page);
        }
        [data-testid="stHeader"] { background: rgba(245,248,246,.88); }
        [data-testid="stToolbar"] { visibility: visible; height: 2.5rem; background: transparent; }
        [data-testid="stBaseButton-header"] { display: none; }
        [data-testid="stDecoration"] { background: linear-gradient(90deg,#075b32,#28a05e,#b5d8be); }
        footer { visibility: hidden; }
        [data-testid="stSidebar"] {
            background: var(--city-paper);
            border-right: 1px solid var(--city-line);
            box-shadow: 5px 0 24px rgba(22,54,33,.035);
        }
        [data-testid="stSidebar"] > div:first-child { padding-top: 1.15rem; }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: var(--city-muted); }
        [data-testid="stSidebar"] [role="radiogroup"] { gap: .3rem; }
        [data-testid="stSidebar"] [role="radiogroup"] label {
            border-radius: 14px;
            padding: .8rem 1rem;
            min-height: 3.25rem;
            width: calc(100% + 2rem) !important;
            margin-left: -1rem !important;
            box-sizing: border-box !important;
            transition: background .15s ease, transform .15s ease;
        }
        [data-testid="stSidebar"] [role="radiogroup"] label p {
            font-size: 1.08rem !important;
            font-weight: 750 !important;
        }
        [data-testid="stSidebar"] [role="radiogroup"] label:hover {
            background: #f1f6f2;
            transform: translateX(2px);
        }
        [data-testid="stSidebar"] [role="radiogroup"] label[data-baseweb="radio"] > div:first-child { display: none; }
        [data-testid="stSidebar"] [role="radiogroup"] label:hover { background: #f1f6f2; }
        [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
            background: var(--city-green);
            color: white;
        }
        [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p { color: white; }
        [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) svg { fill: white; }
        [data-testid="stSidebar"] [role="radiogroup"] input[type="radio"] { accent-color: var(--city-green); }
        .block-container { max-width: 1220px; padding-top: 1.65rem; padding-bottom: 3rem; }
        h1, h2, h3, h4 { color: var(--city-ink); letter-spacing: -.025em; }
        h1 { font-size: clamp(1.8rem, 3vw, 2.55rem) !important; font-weight: 750 !important; }
        h2 { font-size: 1.4rem !important; font-weight: 720 !important; }
        [data-testid="stMarkdownContainer"] p { color: var(--city-ink); }
        [data-testid="stCaptionContainer"] { color: var(--city-muted); }
        .sidebar-brand {
            display: flex; align-items: center; gap: .7rem; padding: .35rem .25rem 1.2rem;
            color: var(--city-ink); font-size: 1.15rem; font-weight: 800; line-height: 1.1;
        }
        .sidebar-brand-icon {
            display: grid; place-items: center; width: 48px; height: 48px; flex: 0 0 48px;
            border-radius: 14px; color: white; background: linear-gradient(145deg,#0c7740,#034323);
            box-shadow: 0 5px 12px rgba(7,91,50,.2); font-size: 1.5rem;
        }
        .sidebar-brand small { display: block; margin-top: .28rem; color: var(--city-muted); font-size: .7rem; font-weight: 500; letter-spacing: .04em; }
        .page-hero {
            position: relative; display: flex; align-items: center; gap: 1rem; overflow: hidden;
            margin: .2rem 0 1.5rem; padding: 1.35rem 1.45rem;
            border: 0; border-radius: 19px; color: white;
            background: linear-gradient(112deg,#063d24 0%,#075b32 58%,#147342 100%);
            box-shadow: 0 10px 25px rgba(5,65,35,.17);
        }
        .page-hero::after { content:""; position:absolute; right:-42px; top:-90px; width:270px; height:270px; border:1px solid rgba(255,255,255,.13); border-radius:50%; box-shadow:0 0 0 30px rgba(255,255,255,.035),0 0 0 60px rgba(255,255,255,.025); }
        .page-hero-icon {
            position:relative; z-index:1; display: grid; place-items: center; width: 58px; height: 58px; flex: 0 0 58px;
            border:1px solid rgba(255,255,255,.25); border-radius: 16px;
            background: rgba(255,255,255,.13); box-shadow:inset 0 1px rgba(255,255,255,.15); font-size: 1.75rem;
        }
        .page-hero > div:last-child { position:relative; z-index:1; }
        .page-hero-eyebrow { margin: 0 0 .25rem; color: #c5e7cf; font-size: .69rem; font-weight: 850; letter-spacing: .15em; }
        .page-hero h1 { margin: 0; color: white; line-height: 1.1; text-shadow:0 1px 1px rgba(0,0,0,.12); }
        .page-hero p { margin: .4rem 0 0; color: rgba(255,255,255,.84); }
        .landing-hero {
            position: relative; display: flex; align-items: flex-end; min-height: 250px;
            margin: .2rem 0 1.2rem; overflow: hidden; border-radius: 20px;
            background: var(--city-green-dark); color: white;
            box-shadow: 0 8px 24px rgba(20,55,33,.12);
        }
        .landing-hero > img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
        .landing-hero::after { content: ""; position: absolute; inset: 0; background: linear-gradient(90deg,rgba(4,43,25,.86),rgba(4,43,25,.3)); }
        .landing-hero-copy { position: relative; z-index: 1; max-width: 720px; padding: 1.5rem 1.7rem; color: white; }
        .landing-hero-copy .eyebrow { color: #cde7d4; font-size: .72rem; font-weight: 800; letter-spacing: .14em; }
        .landing-hero-copy h1 { margin: .35rem 0; color: white; font-size: clamp(1.7rem,3.5vw,2.6rem) !important; line-height: 1.1; }
        .landing-hero-copy p { margin: 0; color: rgba(255,255,255,.92); font-size: 1.05rem; }
        .landing-hero-empty { min-height: 215px; align-items: center; }
        .landing-hero-empty::after { background: radial-gradient(circle at 85% 15%,rgba(137,190,151,.35),transparent 32%),linear-gradient(120deg,#064426,#0b6740); }
        .comparison-heading { margin: 0 0 .25rem; font-size: 1.18rem; font-weight: 750; }
        .comparison-label { display: inline-block; margin-bottom: .45rem; padding: .18rem .65rem; border-radius: 999px; background: #e8f3eb; color: #075b32; font-size: .72rem; font-weight: 750; }
        .comparison-arrow { display: grid; place-items: center; width: 42px; height: 42px; margin: auto; border-radius: 50%; background: white; color: var(--city-green); box-shadow: 0 2px 10px rgba(20,55,33,.15); font-size: 1.5rem; font-weight: 750; }
        .comparison-card-note { color: var(--city-muted); text-align: center; font-size: .83rem; }
        .project-description-strip { display: flex; align-items: center; gap: .75rem; margin: .7rem 0 1.2rem; padding: .8rem 1rem; border-radius: 12px; background: var(--city-green-soft); color: var(--city-green-dark); }
        .project-description-strip .leaf { font-size: 1.5rem; }
        .section-kicker { color: var(--city-green); font-size: .72rem; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; }
        [data-testid="stFileUploaderDropzone"] {
            border: 1.5px dashed #83ad91; border-radius: 16px; background: rgba(255,255,255,.94);
            box-shadow: 0 4px 15px rgba(20,55,33,.04);
        }
        [data-testid="stFileUploaderDropzone"]:hover { border-color: var(--city-green); background: #fbfdfb; }
        [data-testid="stImage"] img { border-radius: 12px; }
        [data-testid="stCustomComponentV1"] { border-radius: 15px; }
        [data-testid="stMetric"] {
            padding: .85rem .9rem; border: 1px solid #e0ebe3; border-radius: 14px;
            background: var(--city-green-soft);
        }
        [data-testid="stMetricLabel"] { color: var(--city-green-dark); }
        [data-testid="stMetricValue"] { color: var(--city-ink); }
        .stButton > button, [data-testid="stFormSubmitButton"] > button {
            min-height: 2.7rem; border-radius: 11px; border: 1px solid var(--city-green);
            background: linear-gradient(115deg,#075b32,#0d7540); color: white; font-weight: 700;
            box-shadow: 0 3px 8px rgba(7,91,50,.12);
            transition: background .15s ease, transform .15s ease, box-shadow .15s ease;
        }
        .stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
            border-color: var(--city-green-dark); background: linear-gradient(115deg,#064426,#075b32); color: white;
            box-shadow: 0 6px 14px rgba(7,91,50,.2); transform: translateY(-1px);
        }
        .stButton > button p, [data-testid="stFormSubmitButton"] > button p { color: white !important; }
        [data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea,
        [data-testid="stSelectbox"] [data-baseweb="select"] > div {
            border-radius: 11px;
        }
        [data-testid="stTextInput"] input:focus, [data-testid="stTextArea"] textarea:focus { border-color:#419264; box-shadow:0 0 0 2px rgba(22,134,77,.13); }
        [data-testid="stVerticalBlockBorderWrapper"] {
            border-color: var(--city-line); border-radius: 17px; background: white;
            box-shadow: 0 5px 18px rgba(20,55,33,.045);
        }
        .editor-step-heading { display:flex; align-items:center; gap:.8rem; margin:0 0 .85rem; }
        .editor-step-number { display:grid; place-items:center; width:42px; height:42px; flex:0 0 42px; border-radius:13px; background:linear-gradient(145deg,#e6f3e9,#d3ead9); color:var(--city-green); font-size:.82rem; font-weight:850; box-shadow:inset 0 0 0 1px rgba(7,91,50,.08); }
        .editor-step-heading h2 { margin:0; font-size:1.25rem!important; line-height:1.15; }
        .editor-step-heading p { margin:.23rem 0 0; color:var(--city-muted); font-size:.88rem; }
        .st-key-upload_panel, .st-key-drawing_panel, .st-key-comparison_panel,
        .st-key-results_panel, .st-key-proposal_panel { margin:0 0 1.25rem; }
        .st-key-image_source [role="radiogroup"] { gap:.55rem; }
        .st-key-image_source [role="radiogroup"] label { padding:.48rem .8rem; border:1px solid var(--city-line); border-radius:11px; background:white; }
        .st-key-image_source [role="radiogroup"] label[data-baseweb="radio"] > div:first-child { display:none; }
        .st-key-image_source [role="radiogroup"] label:has(input:checked) { border-color:#93b9a0; background:var(--city-green-soft); color:var(--city-green-dark); font-weight:750; }
        .st-key-image_source [role="radiogroup"] input[type="radio"] { accent-color:var(--city-green); }
        .st-key-drawing_panel [data-testid="stCustomComponentV1"] { overflow:hidden !important; border:1px solid #e4ebe6; border-radius:14px; box-shadow:0 3px 12px rgba(20,55,33,.05); }\n        
        .st-key-comparison_panel [data-testid="stImage"] img { border:1px solid #e7ece8; }
        .editor-result-caption { margin:.15rem 0 .8rem; color:var(--city-muted); font-size:.9rem; }        .city-project-card {
            display: block; height: 100%; overflow:hidden; margin: 0 0 8px;
            border: 1px solid #e0e9e2; border-radius: 18px; color: inherit;
            background: white; text-decoration: none !important;
            box-shadow: 0 6px 20px rgba(20,55,33,.065);
            transition: border-color .18s, box-shadow .18s, transform .18s;
        }
        .city-project-card:hover {
            border-color: #75a786; box-shadow: 0 13px 28px rgba(20,55,33,.14);
            transform: translateY(-3px);
        }
        .project-card-visual { position:relative; height:245px; overflow:hidden; background:#e9f0eb; }
        .project-card-visual::after { content:""; position:absolute; inset:35% 0 0; background:linear-gradient(transparent,rgba(3,35,20,.82)); pointer-events:none; }
        .project-card-visual img {
            display: block; width: 100%; height: 100%; object-fit: cover;
            transition: transform .35s ease;
        }
        .city-project-card:hover .project-card-visual img { transform:scale(1.035); }
        .project-card-overlay { position:absolute; z-index:1; right:1rem; bottom:.9rem; left:1rem; color:white; }
        .city-project-card .project-location { display:inline-block; margin:0 0 .45rem; padding:.25rem .6rem; border:1px solid rgba(255,255,255,.23); border-radius:999px; background:rgba(5,50,28,.7); color:white; font-size:.73rem; font-weight:700; backdrop-filter:blur(5px); }
        .city-project-card h3 { margin:0; color:white; font-size:1.17rem; line-height:1.2; text-shadow:0 1px 3px rgba(0,0,0,.25); }
        .project-card-open { position:absolute; z-index:2; top:.8rem; right:.8rem; display:grid; place-items:center; width:36px; height:36px; border:1px solid rgba(255,255,255,.7); border-radius:50%; background:rgba(255,255,255,.93); color:var(--city-green); font-size:1.15rem; box-shadow:0 3px 9px rgba(0,0,0,.12); }
        .project-card-copy { padding:.9rem 1rem .95rem; }
        .city-project-card p { min-height:2.75em; margin:0 0 .7rem; color:var(--city-muted); line-height:1.42; }
        .project-card-link { display:flex; align-items:center; justify-content:space-between; padding-top:.65rem; border-top:1px solid #edf1ee; color:var(--city-green); font-size:.83rem; font-weight:800; }
        .project-card-link b { display:grid; place-items:center; width:27px; height:27px; border-radius:50%; background:var(--city-green-soft); font-size:1rem; }
        [data-testid="stImage"] figcaption { color: var(--city-muted); }
        @media (max-width: 700px) {
            .block-container { padding: 1rem 1rem 2rem; }
            .page-hero { align-items: flex-start; padding: .95rem; gap: .75rem; }
            .page-hero-icon { width: 48px; height: 48px; flex-basis: 48px; font-size: 1.4rem; }
            .page-hero h1 { font-size:1.6rem!important; }
            .page-hero p { font-size:.88rem; line-height:1.45; }
            .editor-step-heading { align-items:flex-start; }
            .editor-step-number { width:36px; height:36px; flex-basis:36px; border-radius:11px; }
            .editor-step-heading h2 { font-size:1.1rem!important; }
            .project-card-visual { height:215px; }
            .city-project-card p { min-height:0; }
            .landing-hero { min-height: 200px; }
            .landing-hero-copy { padding: 1rem; }
        }
        /* Visual direction: warm, calm city-green, inspired by the supplied layout. */
        :root {
            --city-green: #075333;
            --city-green-dark: #063e2b;
            --city-green-bright: #14804d;
            --city-green-soft: #e7f2e9;
            --city-ink: #17231c;
            --city-muted: #68756c;
            --city-line: #e4eae5;
            --city-paper: #ffffff;
            --city-page: #f3f6f3;
        }
        [data-testid="stAppViewContainer"] {
            background:
                radial-gradient(ellipse at 92% 0%, rgba(201,224,207,.34), transparent 34%),
                #f3f6f3;
        }
        [data-testid="stSidebar"] {
            background: #fff;
            border-right: 1px solid #e6ece7;
            box-shadow: 8px 0 28px rgba(13,54,31,.045);
        }
        .block-container { max-width: 1160px; padding-top: 1.05rem; padding-bottom: 3rem; }
        .brand-header {
            position: relative; isolation: isolate; display: flex; align-items: flex-end;
            overflow: hidden; min-height: 138px; margin: .15rem 0 1.15rem;
            padding: 1.35rem 1.55rem; border: 0; border-radius: 20px;
            background: linear-gradient(120deg,#075333,#063e2b);
            box-shadow: 0 7px 22px rgba(18,52,30,.12);
        }
        .brand-header-image {
            position: absolute; z-index: -2; inset: 0;
            display: block; width: 100%; height: 100%;
            object-fit: cover; object-position: center 54%;
            border: 0; border-radius: inherit;
        }
        .brand-header::before {
            content: ""; position: absolute; z-index: -1; inset: 0;
            background: linear-gradient(90deg,
                rgba(2,34,21,.88) 0%,
                rgba(3,43,27,.70) 48%,
                rgba(3,43,27,.30) 100%);
        }
        .brand-header-copy { position: relative; z-index: 1; min-width: 0; max-width: 760px; }
        .brand-header-title {
            margin: 0; color: #fff; font-size: clamp(1.45rem,3vw,2.15rem);
            font-weight: 850; letter-spacing: -.045em; line-height: 1.05;
            text-shadow: 0 2px 9px rgba(0,0,0,.25);
        }
        .brand-header-subtitle {
            margin: .38rem 0 0; color: rgba(255,255,255,.92);
            font-size: clamp(.85rem,1.35vw,1rem); font-weight: 560;
            text-shadow: 0 1px 5px rgba(0,0,0,.3);
        }
        .page-hero {
            position: relative; display: flex; align-items: center; gap: 1rem;
            overflow: hidden; margin: .2rem 0 1.2rem; padding: 1.15rem 1.3rem;
            border: 1px solid #e4ebe5; border-radius: 19px;
            color: var(--city-ink); background: #fff;
            box-shadow: 0 5px 18px rgba(18,52,30,.05);
        }
        .page-hero::after { content: none; }
        .page-hero-icon {
            position: relative; z-index: 1; display: grid; place-items: center;
            width: 54px; height: 54px; flex: 0 0 54px;
            border: 0; border-radius: 15px; color: #fff;
            background: linear-gradient(145deg,#0d7547,#063e2b);
            box-shadow: 0 4px 11px rgba(7,83,51,.16); font-size: 1.55rem;
        }
        .page-hero > div:last-child { position: relative; z-index: 1; }
        .page-hero-eyebrow {
            margin: 0 0 .22rem; color: #0b7044; font-size: .68rem;
            font-weight: 850; letter-spacing: .14em;
        }
        .page-hero h1 {
            margin: 0; color: #17231c; line-height: 1.08;
            font-size: clamp(1.45rem,2.7vw,2.1rem) !important;
            font-weight: 850 !important; letter-spacing: -.045em;
        }
        .page-hero p { margin: .38rem 0 0; color: #66736a; font-size: .94rem; }
        [data-testid="stVerticalBlockBorderWrapper"] {
            border: 1px solid #e5ebe6; border-radius: 20px;
            background: #fff; box-shadow: 0 5px 20px rgba(18,52,30,.045);
        }
        .editor-step-heading { gap: .75rem; margin: 0 0 1rem; }
        .editor-step-number {
            width: 40px; height: 40px; flex-basis: 40px; border-radius: 13px;
            background: #e5f1e7; color: #075333; font-size: .78rem;
        }
        .editor-step-heading h2 {
            margin: 0; color: #17231c; font-size: 1.22rem !important;
            font-weight: 820 !important; letter-spacing: -.035em;
        }
        .editor-step-heading p { color: #69756c; font-size: .88rem; }
        [data-testid="stImage"] img {
            border-radius: 15px; border: 1px solid rgba(20,65,38,.06);
        }
        .stButton > button, [data-testid="stFormSubmitButton"] > button {
            min-height: 2.75rem; border-radius: 13px; border: 1px solid #075333;
            background: linear-gradient(110deg,#075333,#0b7044);
            box-shadow: 0 4px 10px rgba(7,83,51,.13);
            font-weight: 760;
        }
        .stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
            border-color: #063e2b; background: #063e2b;
            box-shadow: 0 6px 15px rgba(7,83,51,.17); transform: translateY(-1px);
        }
        [data-testid="stMetric"] {
            border: 1px solid #e1ece3; border-radius: 17px;
            background: #edf5ee; padding: .8rem .85rem;
        }
        .city-project-card {
            border: 1px solid #e3ebe5; border-radius: 20px;
            box-shadow: 0 5px 20px rgba(18,52,30,.06);
        }
        .project-card-visual { height: 260px; background: #e8f0e9; }
        .project-card-visual::after {
            inset: 28% 0 0;
            background: linear-gradient(180deg,rgba(3,40,25,0),rgba(3,40,25,.82));
        }
        .project-card-overlay { right: 1.05rem; bottom: 1rem; left: 1.05rem; }
        .city-project-card h3 {
            font-size: clamp(1.1rem,1.4vw,1.28rem);
            font-weight: 820; letter-spacing: -.025em;
        }
        .project-card-copy { padding: 1rem 1.05rem 1.05rem; }
        .st-key-drawing_panel [data-testid="stCustomComponentV1"] {
            border: 1px solid #e1eae3; border-radius: 17px;
            box-shadow: 0 4px 15px rgba(18,52,30,.06);
        }
        @media (max-width: 700px) {
            .block-container { padding: .65rem .8rem 2rem; }
            .brand-header { min-height: 112px; padding: 1rem 1.05rem; border-radius: 17px; }
            .brand-header-title { font-size: 1.5rem; }
            .brand-header-subtitle { font-size: .82rem; }
            .page-hero { padding: .9rem; gap: .75rem; border-radius: 17px; }
            .page-hero-icon { width: 46px; height: 46px; flex-basis: 46px; border-radius: 13px; font-size: 1.3rem; }
            .page-hero h1 { font-size: 1.48rem !important; }
            .page-hero p { font-size: .83rem; }
            .project-card-visual { height: 220px; }
        }

        /* Premium styling for the proposal editor only. */
        .editor-page-hero {
            position: relative; isolation: isolate; overflow: hidden;
            margin: .15rem 0 1.35rem; padding: 1.45rem 1.55rem 1.25rem;
            border: 1px solid rgba(255,255,255,.55); border-radius: 22px;
            color: #fff;
            background: linear-gradient(118deg,#052f21 0%,#075333 54%,#16804d 100%);
            box-shadow: 0 12px 28px rgba(5,70,42,.16);
        }
        .editor-page-hero::before {
            content: ""; position: absolute; z-index: -1;
            width: 310px; height: 310px; right: -78px; top: -190px;
            border: 1px solid rgba(255,255,255,.20); border-radius: 50%;
            box-shadow: 0 0 0 27px rgba(255,255,255,.045),
                        0 0 0 55px rgba(255,255,255,.035),
                        0 0 0 84px rgba(255,255,255,.025);
        }
        .editor-page-kicker {
            display: inline-flex; align-items: center; gap: .5rem;
            margin: 0 0 .58rem; padding: .3rem .66rem;
            border: 1px solid rgba(255,255,255,.25); border-radius: 999px;
            background: rgba(255,255,255,.10); color: #d7eee0;
            font-size: .66rem; font-weight: 850; letter-spacing: .15em;
        }
        .editor-page-hero h1 {
            max-width: 760px; margin: 0; color: #fff;
            font-size: clamp(1.65rem,3.2vw,2.45rem) !important;
            line-height: 1.04; font-weight: 860 !important;
            letter-spacing: -.05em;
        }
        .editor-page-hero p {
            max-width: 690px; margin: .52rem 0 1rem;
            color: rgba(255,255,255,.86); font-size: .96rem;
        }
        .editor-page-flow {
            display: flex; flex-wrap: wrap; align-items: center; gap: .45rem;
            color: rgba(255,255,255,.92);
        }
        .editor-page-flow span {
            display: inline-flex; align-items: center;
            padding: .32rem .62rem; border: 1px solid rgba(255,255,255,.20);
            border-radius: 999px; background: rgba(255,255,255,.085);
            font-size: .72rem; font-weight: 700;
        }
        .editor-page-flow i {
            width: 15px; height: 1px; background: rgba(255,255,255,.40);
        }
        .editor-step-heading { gap: .82rem; margin: 0 0 1rem; }
        .editor-step-number {
            display: grid; place-items: center; width: 43px; height: 43px;
            flex: 0 0 43px; border: 1px solid rgba(255,255,255,.55);
            border-radius: 14px; color: #fff;
            background: linear-gradient(145deg,#0b7044,#063e2b);
            box-shadow: 0 5px 12px rgba(7,83,51,.18);
            font-size: .78rem; font-weight: 900;
        }
        .editor-step-heading h2 {
            color: #16271d; font-size: 1.28rem !important;
            font-weight: 850 !important; letter-spacing: -.04em;
        }
        .editor-step-heading p { color: #718078; font-size: .9rem; }
        .st-key-upload_panel [data-testid="stVerticalBlockBorderWrapper"],
        .st-key-drawing_panel [data-testid="stVerticalBlockBorderWrapper"],
        .st-key-comparison_panel [data-testid="stVerticalBlockBorderWrapper"],
        .st-key-results_panel [data-testid="stVerticalBlockBorderWrapper"],
        .st-key-proposal_panel [data-testid="stVerticalBlockBorderWrapper"] {
            border: 1px solid #e0eae2; border-radius: 22px;
            background: linear-gradient(145deg,#fff 68%,#f8fbf8 100%);
            box-shadow: 0 7px 22px rgba(15,57,33,.055);
            transition: border-color .18s ease, box-shadow .18s ease;
        }
        .st-key-upload_panel [data-testid="stVerticalBlockBorderWrapper"]:hover,
        .st-key-drawing_panel [data-testid="stVerticalBlockBorderWrapper"]:hover,
        .st-key-comparison_panel [data-testid="stVerticalBlockBorderWrapper"]:hover,
        .st-key-results_panel [data-testid="stVerticalBlockBorderWrapper"]:hover,
        .st-key-proposal_panel [data-testid="stVerticalBlockBorderWrapper"]:hover {
            border-color: #c8ddce;
            box-shadow: 0 10px 27px rgba(15,57,33,.075);
        }
        /* Premium drag-and-drop upload surface on the editor page. */
        .st-key-upload_panel [data-testid="stFileUploaderDropzone"] {
            position: relative;
            min-height: 176px;
            padding: 1.25rem 1.35rem !important;
            border: 2px dashed #91b99c !important;
            border-radius: 21px !important;
            background:
                radial-gradient(circle at 12% 18%,rgba(190,220,197,.30),transparent 25%),
                radial-gradient(circle at 88% 85%,rgba(205,229,210,.34),transparent 28%),
                linear-gradient(140deg,#fbfefb 0%,#eff7f0 100%) !important;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.95),
                        0 5px 16px rgba(19,73,42,.045) !important;
            transition: border-color .2s ease, background .2s ease,
                        box-shadow .2s ease, transform .2s ease;
        }
        .st-key-upload_panel [data-testid="stFileUploaderDropzone"] > div {
            align-items: center;
            gap: .7rem;
        }
        .st-key-upload_panel [data-testid="stFileUploaderDropzone"] svg {
            width: 29px !important; height: 29px !important;
            padding: 10px;
            box-sizing: content-box;
            border-radius: 14px;
            color: #0b7044 !important;
            background: #e0f0e3;
            transition: transform .2s ease, background .2s ease;
        }
        .st-key-upload_panel [data-testid="stFileUploaderDropzone"] p,
        .st-key-upload_panel [data-testid="stFileUploaderDropzone"] small {
            color: #315d40 !important;
        }
        .st-key-upload_panel [data-testid="stFileUploaderDropzone"] button {
            min-height: 2.55rem;
            padding: .35rem 1rem !important;
            border: 1px solid #b7d2bd !important;
            border-radius: 12px !important;
            color: #075333 !important;
            background: rgba(255,255,255,.92) !important;
            box-shadow: 0 2px 6px rgba(12,75,42,.055) !important;
            font-weight: 760 !important;
            transition: background .18s ease, border-color .18s ease,
                        transform .18s ease, box-shadow .18s ease;
        }
        .st-key-upload_panel [data-testid="stFileUploaderDropzone"] button p {
            color: #075333 !important;
            font-weight: 760 !important;
        }
        .st-key-upload_panel [data-testid="stFileUploaderDropzone"]:hover,
        .st-key-upload_panel [data-testid="stFileUploaderDropzone"]:focus-within {
            border-color: #16794a !important;
            background:
                radial-gradient(circle at 12% 18%,rgba(174,217,185,.38),transparent 27%),
                linear-gradient(140deg,#f6fcf7 0%,#e8f4eb 100%) !important;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.98),
                        0 9px 22px rgba(11,91,49,.09) !important;
        }
        .st-key-upload_panel [data-testid="stFileUploaderDropzone"]:hover svg {
            transform: translateY(-2px);
            background: #d3ead8;
        }
        .st-key-upload_panel [data-testid="stFileUploaderDropzone"] button:hover {
            border-color: #75a986 !important;
            background: #f4faf5 !important;
            box-shadow: 0 4px 10px rgba(12,75,42,.09) !important;
            transform: translateY(-1px);
        }
        .st-key-upload_panel [data-testid="stFileUploaderDropzone"] button:hover p {
            color: #06452b !important;
        }
        .st-key-upload_panel [role="radiogroup"] { gap: .55rem; }
        .st-key-upload_panel [role="radiogroup"] label {
            padding: .48rem .82rem; border: 1px solid #e0eae2;
            border-radius: 12px; background: #fff;
            transition: background .16s ease, border-color .16s ease;
        }
        .st-key-upload_panel [role="radiogroup"] label:has(input:checked) {
            border-color: #9dc5a8; background: #eaf5ec;
            color: #064b30; font-weight: 750;
        }
        .st-key-drawing_panel [data-testid="stCustomComponentV1"] {
            overflow: hidden !important; border: 1px solid #dfeae2;
            border-radius: 17px; background: #f8fbf8;
            box-shadow: 0 5px 18px rgba(15,57,33,.07);
        }
        .st-key-drawing_panel [data-testid="stSelectbox"] [data-baseweb="select"] > div,
        .st-key-drawing_panel [data-testid="stSlider"],
        .st-key-drawing_panel [data-testid="stColorPicker"] {
            border-radius: 13px;
        }
        .st-key-comparison_panel [data-testid="stImage"] img,
        .st-key-results_panel [data-testid="stImage"] img {
            border-radius: 17px; box-shadow: 0 4px 13px rgba(15,57,33,.055);
        }
        .st-key-results_panel [data-testid="stMetric"] {
            min-height: 100px; border: 1px solid #dceade;
            border-radius: 18px; background: linear-gradient(145deg,#f0f7f1,#e5f1e7);
            box-shadow: inset 0 1px 0 rgba(255,255,255,.85);
        }
        .st-key-proposal_panel [data-testid="stForm"] {
            padding: .9rem; border: 1px solid #e2ece4;
            border-radius: 17px; background: #f8fbf8;
        }
        .st-key-proposal_panel [data-testid="stFormSubmitButton"] > button {
            width: 100%; min-height: 3rem; border-radius: 14px;
            background: linear-gradient(110deg,#075333,#12804d);
            box-shadow: 0 6px 16px rgba(7,83,51,.18);
            font-size: .96rem; font-weight: 820;
        }
        .st-key-proposal_panel [data-testid="stFormSubmitButton"] > button:hover {
            background: linear-gradient(110deg,#063e2b,#075333);
            box-shadow: 0 9px 20px rgba(7,83,51,.22);
        }
        .st-key-drawing_panel .stButton > button {
            border-color: #d7e5da; color: #235b3c;
            background: #f0f7f1; box-shadow: none;
        }
        .st-key-drawing_panel .stButton > button p { color: #235b3c !important; }
        @media (max-width: 700px) {
            .editor-page-hero { padding: 1.05rem 1rem 1rem; border-radius: 19px; }
            .editor-page-hero h1 { font-size: 1.72rem !important; }
            .editor-page-hero p { font-size: .86rem; line-height: 1.45; }
            .editor-page-flow { gap: .32rem; }
            .editor-page-flow span { padding: .28rem .5rem; font-size: .66rem; }
            .editor-page-flow i { width: 8px; }
            .editor-step-number { width: 37px; height: 37px; flex-basis: 37px; }
            .st-key-upload_panel [data-testid="stFileUploaderDropzone"] { min-height: 150px; padding: .9rem !important; border-radius: 18px !important; }
        }

        /* Elegant search field on the start page */\n        .project-search-intro { display:flex; align-items:center; gap:.85rem; margin:.1rem 0 .45rem; }\n        .project-search-symbol { display:grid; place-items:center; width:44px; height:44px; flex:0 0 44px; border:1px solid #dceade; border-radius:15px; color:#075333; background:linear-gradient(145deg,#fff,#eaf5ec); font-size:1.55rem; box-shadow:0 4px 12px rgba(7,83,51,.07); }\n        .project-search-title { color:#17231c; font-size:1.02rem; font-weight:830; letter-spacing:-.025em; }\n        .project-search-subtitle { color:#718078; font-size:.82rem; margin-top:.12rem; }\n        .st-key-project_location_search [data-testid="stTextInput"] { margin:0 0 1.15rem; }\n        .st-key-project_location_search input { min-height:3.35rem !important; padding:0 1.05rem !important; border:1.5px solid #d6e5da !important; border-radius:18px !important; background:linear-gradient(120deg,#fff,#f8fcf8) !important; color:#17231c !important; font-size:1rem !important; box-shadow:0 5px 18px rgba(7,83,51,.055) !important; transition:border-color .2s ease, box-shadow .2s ease, transform .2s ease !important; }\n        .st-key-project_location_search input:focus { border-color:#16804d !important; box-shadow:0 0 0 4px rgba(22,128,77,.12),0 8px 22px rgba(7,83,51,.07) !important; }\n        .st-key-project_location_search input::placeholder { color:#829188 !important; }\n        .projects-section-heading {
            display: flex; align-items: center; gap: .85rem;
            margin: .25rem 0 1.15rem; padding: .2rem .1rem;
        }
        .projects-section-accent {
            width: 5px; height: 43px; flex: 0 0 5px;
            border-radius: 999px;
            background: linear-gradient(180deg,#16804d,#063e2b);
            box-shadow: 0 3px 9px rgba(7,83,51,.18);
        }
        .projects-section-copy { min-width: max-content; }
        .projects-section-kicker {
            margin: 0 0 .17rem; color: #18804e;
            font-size: .64rem; font-weight: 850; letter-spacing: .16em;
        }
        .projects-section-title {
            margin: 0; color: #17231c; font-size: clamp(1.25rem,2vw,1.58rem);
            line-height: 1.08; font-weight: 850; letter-spacing: -.045em;
        }
        .projects-section-line {
            height: 1px; flex: 1 1 auto; margin: .55rem .15rem 0;
            background: linear-gradient(90deg,#d9e7dc,rgba(217,231,220,0));
        }
        .projects-section-count {
            margin-top: .55rem; padding: .34rem .68rem;
            border: 1px solid #dceade; border-radius: 999px;
            background: #edf5ee; color: #326344;
            font-size: .64rem; font-weight: 800; letter-spacing: .08em;
            white-space: nowrap;
        }
        @media (max-width: 520px) {
            .projects-section-heading { gap: .65rem; }
            .projects-section-count { font-size: .59rem; padding: .3rem .5rem; }
            .projects-section-copy { min-width: 0; }
            .projects-section-title { font-size: 1.24rem; }
        }
        
        /* Unified wide, rounded input styling across the app */
        [data-testid="stTextInput"] input,
        [data-testid="stNumberInput"] input,
        [data-testid="stDateInput"] input,
        [data-testid="stTimeInput"] input,
        [data-testid="stTextArea"] textarea,
        [data-testid="stSelectbox"] [data-baseweb="select"] > div,
        [data-testid="stMultiSelect"] [data-baseweb="select"] > div {
            min-height: 3.35rem !important; border: 1.5px solid #d8e6dc !important;
            border-radius: 17px !important; background: linear-gradient(120deg,#fff,#f8fcf8) !important;
            box-shadow: 0 4px 16px rgba(7,83,51,.045) !important;
            transition: border-color .2s ease, box-shadow .2s ease, background .2s ease !important;
        }
        [data-testid="stTextInput"] input, [data-testid="stNumberInput"] input,
        [data-testid="stDateInput"] input, [data-testid="stTimeInput"] input,
        [data-testid="stTextArea"] textarea { padding: .8rem 1rem !important; font-size: 1rem !important; }
        [data-testid="stTextInput"] input:focus, [data-testid="stNumberInput"] input:focus,
        [data-testid="stDateInput"] input:focus, [data-testid="stTimeInput"] input:focus,
        [data-testid="stTextArea"] textarea:focus,
        [data-testid="stSelectbox"] [data-baseweb="select"] > div:focus-within,
        [data-testid="stMultiSelect"] [data-baseweb="select"] > div:focus-within {
            border-color:#16804d !important; box-shadow:0 0 0 4px rgba(22,128,77,.12),0 7px 20px rgba(7,83,51,.06) !important;
        }
        [data-testid="stTextArea"] textarea { min-height: 110px; border-radius:17px !important; }
        [data-testid="stSelectbox"] [data-baseweb="select"] > div,
        [data-testid="stMultiSelect"] [data-baseweb="select"] > div { padding-left:.55rem; }
        [data-testid="stFileUploaderDropzone"] { border-radius:20px !important; padding:1.15rem !important; }
        [data-testid="stForm"] { border-radius:20px; }
        [data-testid="stCheckbox"] label, [data-testid="stRadio"] label { border-radius:12px; }
        @media (max-width:700px) {
            [data-testid="stTextInput"] input, [data-testid="stNumberInput"] input,
            [data-testid="stDateInput"] input, [data-testid="stTimeInput"] input,
            [data-testid="stSelectbox"] [data-baseweb="select"] > div,
            [data-testid="stMultiSelect"] [data-baseweb="select"] > div { min-height:3.1rem !important; border-radius:15px !important; }
        }
        
        /* Keep the landing-page search input flush inside its wrapper (no offset/double frame). */
        .st-key-project_location_search [data-baseweb="input"] {
            width:100% !important; box-sizing:border-box !important;
            border:1.5px solid #d6e5da !important; border-radius:18px !important;
            overflow:hidden !important; box-shadow:0 5px 18px rgba(7,83,51,.055) !important;
            background:linear-gradient(120deg,#fff,#f8fcf8) !important;
        }
        .st-key-project_location_search [data-baseweb="input"] input {
            width:100% !important; box-sizing:border-box !important;
            border:0 !important; outline:0 !important; border-radius:0 !important;
            box-shadow:none !important; background:transparent !important;
            min-height:3.35rem !important; margin:0 !important;
        }
        .st-key-project_location_search [data-baseweb="input"]:focus-within {
            border-color:#16804d !important;
            box-shadow:0 0 0 4px rgba(22,128,77,.12),0 8px 22px rgba(7,83,51,.07) !important;
        }
        .st-key-project_location_search [data-baseweb="input"] input:focus {
            border:0 !important; box-shadow:none !important; outline:0 !important;
        }

        /* Apply the same flush frame treatment to inputs on the editor page. */
        .st-key-upload_panel [data-testid="stTextInput"] [data-baseweb="input"],
        .st-key-drawing_panel [data-testid="stTextInput"] [data-baseweb="input"],
        .st-key-comparison_panel [data-testid="stTextInput"] [data-baseweb="input"],
        .st-key-results_panel [data-testid="stTextInput"] [data-baseweb="input"],
        .st-key-proposal_panel [data-testid="stTextInput"] [data-baseweb="input"],
        [data-testid="stTextInput"] [data-baseweb="input"] {
            width:100% !important; box-sizing:border-box !important;
            border:1.5px solid #d6e5da !important; border-radius:18px !important;
            overflow:hidden !important; box-shadow:0 5px 18px rgba(7,83,51,.055) !important;
            background:linear-gradient(120deg,#fff,#f8fcf8) !important;
        }
        [data-testid="stTextInput"] [data-baseweb="input"] input {
            width:100% !important; box-sizing:border-box !important;
            border:0 !important; outline:0 !important; border-radius:0 !important;
            box-shadow:none !important; background:transparent !important;
            min-height:3.35rem !important; margin:0 !important;
        }
        [data-testid="stTextInput"] [data-baseweb="input"]:focus-within {
            border-color:#16804d !important;
            box-shadow:0 0 0 4px rgba(22,128,77,.12),0 8px 22px rgba(7,83,51,.07) !important;
        }
        [data-testid="stTextInput"] [data-baseweb="input"] input:focus {
            border:0 !important; box-shadow:none !important; outline:0 !important;
        }

        /* Prevent decorated fields from overflowing or being clipped */
        [data-testid="stTextInput"], [data-testid="stNumberInput"], [data-testid="stDateInput"], [data-testid="stTimeInput"], [data-testid="stTextArea"], [data-testid="stSelectbox"], [data-testid="stMultiSelect"] { width:100% !important; min-width:0 !important; }
        [data-testid="stTextInput"] > div, [data-testid="stNumberInput"] > div, [data-testid="stDateInput"] > div, [data-testid="stTimeInput"] > div, [data-testid="stTextArea"] > div, [data-testid="stSelectbox"] [data-baseweb="select"], [data-testid="stMultiSelect"] [data-baseweb="select"] { width:100% !important; max-width:100% !important; min-width:0 !important; box-sizing:border-box !important; }
        [data-testid="stTextInput"] input, [data-testid="stNumberInput"] input, [data-testid="stDateInput"] input, [data-testid="stTimeInput"] input, [data-testid="stTextArea"] textarea { width:100% !important; max-width:100% !important; min-width:0 !important; box-sizing:border-box !important; }
        [data-testid="stSelectbox"] [data-baseweb="select"] > div, [data-testid="stMultiSelect"] [data-baseweb="select"] > div { width:100% !important; max-width:100% !important; box-sizing:border-box !important; }
        .st-key-project_location_search { width:100% !important; max-width:100% !important; overflow:visible !important; }
        
        /* Post frame with overlapping circular author avatar */ 
        .project-post-frame { position:relative; display:flex; align-items:center; min-height:58px; padding:9px 14px 9px 62px; margin:0 0 -1px; border:2px solid #d5e5d9; border-top:3px solid #16804d; border-radius:20px 20px 0 0; background:linear-gradient(120deg,#f7fbf8,#eaf5ec); color:#234a33; font-size:.84rem; font-weight:780; }
        .project-post-avatar { position:absolute; left:-9px; top:-11px; width:58px; height:58px; object-fit:cover; border-radius:50%; border:5px solid #fff; outline:3px solid #16804d; box-shadow:0 5px 16px rgba(7,83,51,.18); background:#e3f1e6; }
        .project-post-avatar-fallback { display:grid; place-items:center; color:#fff; font-size:1.15rem; font-weight:850; background:linear-gradient(145deg,#0d7547,#063e2b); }
        .project-post-author { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
        .city-project-card .project-card-visual { border-radius:0 0 20px 20px; overflow:hidden; }
        .city-project-card { display:block; margin-bottom:1.2rem; }
        /* Profile page: polished cards and identity panel */
        .st-key-profile_hero_card { padding:1.15rem 1.25rem !important; border:1px solid #dceade !important; border-radius:24px !important; background:linear-gradient(135deg,#fff 0%,#f2f8f3 100%) !important; box-shadow:0 12px 30px rgba(7,83,51,.07) !important; margin-bottom:1.15rem; }
        .profile-kicker,.profile-card-label { color:#16804d; font-size:.68rem; font-weight:850; letter-spacing:.15em; margin-bottom:.45rem; }
        .profile-display-name { font-size:clamp(1.65rem,3vw,2.4rem); font-weight:850; letter-spacing:-.045em; color:#17231c; line-height:1.15; margin:.1rem 0 .65rem; }
        .profile-status-pill { display:inline-block; padding:.4rem .75rem; border-radius:999px; background:#e4f2e7; color:#22613b; border:1px solid #cfe4d3; font-size:.78rem; font-weight:750; }
        .st-key-profile_info_card,.st-key-profile_city_card,.st-key-profile_photo_card { border-radius:20px !important; border:1px solid #e0ebe2 !important; background:linear-gradient(145deg,#fff,#f8fbf8) !important; padding:1rem !important; box-shadow:0 5px 16px rgba(7,83,51,.045) !important; }
        .profile-info-value { font-size:1.25rem; font-weight:800; color:#18211b; overflow-wrap:anywhere; }
        .st-key-profile_avatar_panel img { border-radius:50% !important; border:4px solid white !important; box-shadow:0 0 0 2px #cde2d2,0 8px 20px rgba(7,83,51,.12) !important; }
        .st-key-profile_avatar_panel button { border-radius:999px !important; }
        .profile-dialog-intro { margin:.1rem 0 1rem; padding:1rem; border:1px solid #dceade; border-radius:16px; background:linear-gradient(135deg,#f6fbf7,#eaf5ec); color:#345944; line-height:1.5; }
        .profile-avatar-placeholder { display:grid; place-items:center; width:220px; height:220px; border-radius:50%; border:4px solid white; background:linear-gradient(145deg,#0d7547,#063e2b); color:white; font-size:3.4rem; font-weight:850; box-shadow:0 0 0 2px #cde2d2,0 8px 20px rgba(7,83,51,.12); }
        .profile-attribute-label { color:#16804d; font-size:.66rem; font-weight:850; letter-spacing:.12em; margin-bottom:.25rem; }
        .profile-attribute-value { color:#17231c; font-size:1.12rem; font-weight:800; overflow-wrap:anywhere; padding:.55rem .7rem; border:1px solid #dceade; border-radius:14px; background:linear-gradient(120deg,#fff,#f1f8f2); }
        @media(max-width:700px){ .st-key-profile_hero_card{padding:.8rem !important;border-radius:20px !important;} .profile-display-name{font-size:1.55rem;} }

        /* Profile avatar placed on the right, with a circular frame */
        .st-key-profile_avatar_panel [data-testid="stImage"] img { width:220px !important; height:220px !important; object-fit:cover !important; border-radius:50% !important; border:4px solid white !important; box-shadow:0 0 0 2px #cde2d2,0 8px 20px rgba(7,83,51,.12) !important; }
        .st-key-profile_avatar_panel button { border-radius:999px !important; }

        /* Card avatar: keep the full circle visible above the image frame */
        .project-post-frame { padding-top:14px !important; margin-top:10px !important; overflow:visible !important; }
        .project-post-avatar { left:auto !important; right:12px !important; top:-18px !important; width:66px !important; height:66px !important; z-index:5 !important; }
        .project-post-avatar-fallback { position:absolute !important; right:12px !important; top:-18px !important; width:66px !important; height:66px !important; border-radius:50% !important; z-index:5 !important; border:5px solid white !important; outline:3px solid #16804d !important; box-shadow:0 5px 16px rgba(7,83,51,.18) !important; box-sizing:border-box !important; }
        .city-project-card { overflow:visible !important; }
        .project-card-visual { overflow:hidden !important; border-radius:0 0 20px 20px !important; }

        /* Unified modern polish across the app */
        .block-container { max-width: 1280px !important; }
        [data-testid="stAppViewContainer"] { background: radial-gradient(ellipse at 12% 8%,rgba(216,235,222,.55),transparent 25%),radial-gradient(ellipse at 95% 22%,rgba(229,239,231,.45),transparent 22%),#f4f7f4 !important; }
        [data-testid="stSidebar"] { backdrop-filter: blur(14px); }
        [data-testid="stSidebar"] [role="radiogroup"] label { border:1px solid transparent; }
        [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { box-shadow:0 6px 18px rgba(7,83,51,.18); }
        .brand-header,.landing-hero,.editor-page-hero { border-radius:26px !important; box-shadow:0 14px 36px rgba(8,50,29,.13) !important; }
        .page-hero { border-radius:22px !important; box-shadow:0 8px 26px rgba(8,50,29,.07) !important; }
        .editor-page-hero { padding:2rem 2.1rem !important; }
        [data-testid="stVerticalBlockBorderWrapper"] { border-radius:22px !important; box-shadow:0 8px 25px rgba(15,55,32,.055) !important; }
        [data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,[data-testid="stSelectbox"] [data-baseweb="select"] > div,[data-testid="stDateInput"] input { border-radius:14px !important; background:#fff !important; min-height:46px; }
        [data-testid="stFileUploaderDropzone"] { border:2px dashed #91b9a0 !important; border-radius:20px !important; padding:1.15rem !important; background:linear-gradient(145deg,#fff,#f7fbf8) !important; }
        .stButton > button,[data-testid="stFormSubmitButton"] > button { border-radius:14px !important; min-height:48px !important; font-weight:780 !important; letter-spacing:.005em; }
        [data-testid="stImage"] img { border-radius:18px !important; }
        .city-project-card { border-radius:24px !important; box-shadow:0 10px 28px rgba(16,54,32,.08) !important; }
        .city-project-card:hover { box-shadow:0 18px 40px rgba(16,54,32,.15) !important; }
        .project-card-visual { height:270px !important; }
        .project-card-copy { padding:1.15rem !important; }
        .project-post-frame { border-radius:22px 22px 0 0 !important; background:linear-gradient(135deg,#f8fcf9,#eaf5ee) !important; }
        .projects-section-heading { margin:1.3rem 0 1rem; }
        [data-testid="stMetric"] { border-radius:18px !important; box-shadow:inset 0 1px 0 #fff,0 4px 14px rgba(8,50,29,.045); }
        [data-testid="stDialog"] > div { border-radius:26px !important; }
        hr { border-color:#e3ebe5 !important; margin:1.5rem 0 !important; }
        @media(max-width:700px){ .block-container {padding-left:.8rem!important;padding-right:.8rem!important;} .project-card-visual{height:220px!important;} .editor-page-hero{padding:1.2rem!important;} }
        .city-map-legend { display:flex; flex-wrap:wrap; gap:.55rem; margin:.8rem 0 1.1rem; }
        .city-map-legend-item { display:inline-flex; align-items:center; gap:.45rem; padding:.45rem .7rem; border:1px solid #e1e9e3; border-radius:999px; background:#fff; color:#30473a; font-size:.8rem; font-weight:700; box-shadow:0 2px 8px rgba(10,55,30,.04); }
        .city-map-legend-item i { width:12px; height:12px; display:inline-block; border-radius:50%; box-shadow:0 0 0 2px rgba(255,255,255,.9),0 0 0 3px rgba(20,50,30,.12); }


</style>
        """
    )


def render_brand_header(project_image: bytes | None = None) -> None:
    """Render the app identity over a full-width project-photo banner."""
    image = ""
    if project_image:
        image_data = b64encode(project_image).decode("ascii")
        image = (
            f'<img class="brand-header-image" '
            f'src="data:image/png;base64,{image_data}" '
            'alt="" aria-hidden="true">'
        )

    st.html(
        f"""
        <header class="brand-header">
          {image}
          <div class="brand-header-copy">
            <div class="brand-header-title">Meine Stadt. Meine Idee.</div>
            <div class="brand-header-subtitle">Gemeinsam gestalten. Lebenswerte Orte schaffen.</div>
          </div>
        </header>
        """
    )


def render_page_header(eyebrow: str, title: str, description: str) -> None:
    st.html(
        f"""
        <section class="page-hero">
          <div>
            <div class="page-hero-eyebrow">{escape(eyebrow)}</div>
            <h1>{escape(title)}</h1>
            <p>{escape(description)}</p>
          </div>
        </section>
        """
    )


def render_projects_section_heading(project_count: int) -> None:
    """Render the visual heading above the most popular project cards."""
    count_label = "PROJEKT" if project_count == 1 else "PROJEKTE"
    st.html(
        f"""
        <div class="projects-section-heading">
          <span class="projects-section-accent" aria-hidden="true"></span>
          <div class="projects-section-copy">
            <div class="projects-section-kicker">ENTDECKEN</div>
            <h2 class="projects-section-title">Beliebteste Projekte</h2>
          </div>
          <span class="projects-section-line" aria-hidden="true"></span>
          <span class="projects-section-count">{project_count} {count_label}</span>
        </div>
        """
    )


def render_editor_page_header() -> None:
    """Distinct welcome panel for the second-page project editor."""
    st.html(
        """
        <section class="editor-page-hero">
          <div class="editor-page-kicker">DEIN IDEENSTUDIO</div>
          <h1>Mach aus einem Ort deine Idee.</h1>
          <p>Lade ein Foto hoch, zeichne deine Ergänzungen ein und entdecke, wie dein Vorschlag den Ort verändern könnte.</p>
          <div class="editor-page-flow" aria-label="Ablauf">
            <span>01&nbsp; Foto</span><i></i>
            <span>02&nbsp; Zeichnen</span><i></i>
            <span>03&nbsp; Vergleichen</span><i></i>
            <span>04&nbsp; Auswerten</span><i></i>
            <span>05&nbsp; Teilen</span>
          </div>
        </section>
        """
    )


def render_editor_step(number: str, title: str, description: str) -> None:
    st.html(
        f"""
        <div class="editor-step-heading">
          <span class="editor-step-number">{escape(number)}</span>
          <div><h2>{escape(title)}</h2><p>{escape(description)}</p></div>
        </div>
        """
    )

