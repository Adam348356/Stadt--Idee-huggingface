"""Meine Stadt. Meine Idee. – draw ideas on a photo of a public place."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
from html import escape
import json
from pathlib import Path
from uuid import UUID, uuid4

import cv2
import numpy as np
import streamlit as st
from PIL import Image, ImageOps, UnidentifiedImageError
import streamlit_drawable_canvas as drawable_canvas

from classifier import EXPECTED_CLASSES, classify_crop, load_model, read_labels
from image_processing import (
    annotate_regions,
    apply_eraser_paths,
    composite_canvas,
    find_drawings,
    prepare_for_canvas,
    white_background_crop,
)
from user_auth import login as account_login, register as account_register, get_profile_photo, save_profile_photo

from project_store import (
    PROJECTS_DB,
    add_comment,
    describe_project,
    delete_project,
    save_ai_feedback,
    get_ai_feedback_summary,
    get_ai_feedback_for_image,
    load_comments,
    load_featured_project_image,
    load_projects,
    save_project,
    toggle_like,
    validate_project_city,
)
from ui_theme import apply_app_theme, render_brand_header, render_editor_page_header, render_editor_step, render_page_header, render_projects_section_heading


ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "model" / "keras_model.h5"
LABELS_PATH = ROOT / "model" / "labels.txt"

st.set_page_config(page_title="Meine Stadt, meine Idee", layout="wide")
apply_app_theme()
if not st.session_state.get("account_username"):
    render_page_header("WILLKOMMEN", "Meine Stadt, meine Idee", "Registriere dich mit deiner Stadt oder melde dich an, um lokale Projekte zu entdecken.")
    login_col, register_col = st.columns(2)
    with login_col:
        with st.container(border=True):
            st.subheader("Anmelden")
            with st.form("account_login_form"):
                login_username=st.text_input("Benutzername")
                login_password=st.text_input("Passwort",type="password")
                login_submit=st.form_submit_button("Anmelden",use_container_width=True)
            if login_submit:
                result=account_login(login_username,login_password)
                if result:
                    st.session_state["account_username"],st.session_state["account_city"]=result
                    st.rerun()
                else: st.error("Benutzername oder Passwort ist falsch.")
    with register_col:
        with st.container(border=True):
            st.subheader("Registrieren")
            with st.form("account_register_form"):
                reg_username=st.text_input("Benutzername")
                reg_password=st.text_input("Passwort (mind. 10 Zeichen)",type="password")
                reg_city=st.text_input("Wohnstadt",placeholder="Zum Beispiel: Lübeck")
                reg_submit=st.form_submit_button("Konto erstellen",use_container_width=True)
            if reg_submit:
                try:
                    account_register(reg_username,reg_password,reg_city)
                    st.session_state["account_username"]=reg_username.strip().lower()
                    st.session_state["account_city"]=reg_city.strip()
                    st.rerun()
                except ValueError as exc: st.error(str(exc))
    st.stop()
render_brand_header(load_featured_project_image(PROJECTS_DB))


def photo_canvas(
    *,
    background_image: Image.Image,
    fill_color: str,
    stroke_width: int,
    stroke_color: str,
    update_streamlit: bool,
    height: int,
    width: int,
    drawing_mode: str,
    key: str,
    initial_drawing: dict | None = None,
):
    """Canvas with persistent editable drawing objects."""
    return drawable_canvas.st_canvas(
        fill_color="rgba(255, 255, 255, 0.0)",
        stroke_width=stroke_width,
        stroke_color=stroke_color,
        background_image=background_image.convert("RGB"),
        height=height,
        width=width,
        drawing_mode=drawing_mode,
        initial_drawing=initial_drawing,
        update_streamlit=update_streamlit,
        return_image_data=True,
        key=key,
    )


def _submit_comment(project_id: str, voter_id: str, author_key: str, body_key: str) -> None:
    try:
        add_comment(
            project_id,
            st.session_state.get(body_key, ""),
            st.session_state.get(author_key, ""),
            PROJECTS_DB,
        )
    except ValueError as exc:
        st.session_state["project_comment_error"] = str(exc)
    else:
        st.session_state[body_key] = ""
        st.session_state["project_comment_success"] = project_id


def _toggle_project_analysis(project_id: str) -> None:
    key = "project_analysis_open_id"
    if st.session_state.get(key) == project_id:
        st.session_state.pop(key, None)
    else:
        st.session_state[key] = project_id


def _project_difference_text(project: dict) -> str:
    singular = {
        "Bäume": "Baum",
        "Blumenbeete": "Blumenbeet",
        "Grünflächen": "Grünfläche",
        "Bänke": "Bank",
        "Ampeln": "Ampel",
        "Straßenbeleuchtung": "Straßenleuchte",
        "Fahrräder": "Fahrrad",
        "Gebäude & Brücken": "Gebäude oder Brücke",
        "Verkehr": "Verkehrselement",
        "Stadtinfrastruktur": "Infrastrukturelement",
    }
    additions = []
    for label in EXPECTED_CLASSES:
        count = int(project["counts"].get(label, 0))
        if count:
            noun = label if count != 1 else singular.get(label, label)
            additions.append(f"{count} {noun}")
    if not additions:
        return "Im Entwurf wurden keine zusätzlichen Objekte erkannt."
    return "Hinzugefügt: " + " · ".join(additions)


def render_comparison(project: dict, container_key: str) -> None:
    with st.container(border=True, key=container_key):
        st.markdown('<div class="comparison-heading">Vorher-Nachher-Vergleich</div>', unsafe_allow_html=True)
        st.caption("So verändert der Vorschlag den ausgewählten Ort.")
        before_column, arrow_column, after_column = st.columns([1, 0.12, 1], vertical_alignment="center")
        with before_column:
            st.html('<span class="comparison-label">VORHER</span>')
            st.image(project["original_png"], use_container_width=True)
        with arrow_column:
            st.html('<div class="comparison-arrow" aria-hidden="true">→</div>')
        with after_column:
            st.html('<span class="comparison-label">NACHHER</span>')
            st.image(project["edited_png"], use_container_width=True)
        st.markdown(f'<div class="comparison-card-note">{escape(_project_difference_text(project))}</div>', unsafe_allow_html=True)


def render_project_cards(projects: list[dict], voter_id: str) -> None:
    for row_start in range(0, len(projects), 2):
        card_columns = st.columns(2)
        for column, project in zip(card_columns, projects[row_start : row_start + 2]):
            with column:
                description_preview = project["description"].split(".", 1)[0].strip()
                # Start previews show the unboxed draft; classification outlines stay in analysis.
                image_data = b64encode(project["edited_png"]).decode("ascii")
                project_url = f"?projekt={project['id']}"
                location_label = project["location"] or "Ort nicht angegeben"
                author_name = project.get("author", "") or "Stadtidee"
                author_photo = get_profile_photo(author_name) if project.get("author") else None
                author_data = b64encode(author_photo).decode("ascii") if author_photo else ""
                avatar_markup = ('<img class="project-post-avatar" src="data:image/jpeg;base64,' + author_data + '" alt="">' if author_data else '<div class="project-post-avatar project-post-avatar-fallback">' + escape(author_name[:1].upper()) + '</div>')
                card_html = f"""
                    <div class="city-project-card">
                      <div class="project-post-frame">{avatar_markup}<span class="project-post-author">{escape(author_name)}</span></div>
                      <div class="project-card-visual">
                        <img src="data:image/png;base64,{image_data}" alt="Entwurf: {escape(project['title'])}">
                        <div class="project-card-overlay">
                          <span class="project-location">{escape(location_label)}</span>
                          <h3>{escape(project['title'])}</h3>
                        </div>
                      </div>
                      <div class="project-card-copy">
                        <p>{escape(description_preview)}</p>
                      </div>
                    </div>
                """
                with column.container(key="project_card_" + project["id"]):
                    st.html(card_html)
                    # Transparent native action overlays the card, so the preview itself is clickable.
                    if st.button("Projekt öffnen", key="open_project_" + project["id"], use_container_width=True):
                        st.query_params["projekt"] = project["id"]
                        st.rerun()


def show_project_details(project: dict, voter_id: str) -> None:
    project_id = project["id"]
    if st.session_state.get("detail_slider_project") != project_id:
        st.session_state["detail_slider_project"] = project_id
        st.session_state["detail_slider_step"] = 1
        st.session_state.pop("project_analysis_open_id", None)
    step = int(st.session_state.get("detail_slider_step", 1))
    steps = 4

    if st.button("← Zurück zu den Projekten", key=f"detail_back_{project_id}"):
        st.query_params.pop("projekt", None)
        st.query_params.pop("zurueck", None)
        st.session_state.pop("detail_slider_project", None)
        st.rerun()

    submitted_at = datetime.fromisoformat(project["created_at"]).astimezone()
    st.html("""
    <style>
    .detail-progress{display:flex;justify-content:center;gap:10px;margin:1.2rem 0}
    .detail-progress-dot{height:11px;width:11px;border-radius:50%;background:#d7e5dc}
    .detail-progress-dot.active{background:#087344;box-shadow:0 0 0 4px #dceee4}
    .detail-hero{padding:1.1rem 1.4rem;border-radius:20px;background:linear-gradient(130deg,#eaf5ee,#f8fbf9);border:1px solid #d5e8dc;margin-bottom:1rem}
    .detail-kicker{font-size:.75rem;letter-spacing:.13em;color:#327557;font-weight:800}
    </style>
    """)
    st.html(f'<div class="detail-hero"><div class="detail-kicker">PROJEKT · {step} / {steps}</div></div>')
    st.html('<div class="detail-progress">'+''.join(f'<span class="detail-progress-dot {"active" if i==step else ""}"></span>' for i in range(1,steps+1))+'</div>')

    # Reuse the editor's circular arrow styling and arrow glyphs.
    st.html("""
    <style>
    .st-key-detail_prev:has(button:disabled), .st-key-detail_next:has(button:disabled) { display:none !important; }
    .st-key-detail_prev, .st-key-detail_next {
      position: fixed !important; top: 50vh !important; transform: translateY(-50%) !important;
      z-index: 9999 !important; width: 58px !important;
    }
    .st-key-detail_prev { left: max(1.15rem, calc((100vw - 1200px) / 2 - 380px)) !important; }
    .st-key-detail_next { right: max(1.15rem, calc((100vw - 1200px) / 2 - 380px)) !important; }
    .st-key-detail_prev button, .st-key-detail_next button {
      width: 58px !important; height: 58px !important; min-height: 58px !important;
      border-radius: 50% !important; border: 1px solid rgba(15,105,66,.22) !important;
      background: linear-gradient(145deg,#ffffff,#e5f3ea) !important;
      color: #0b7044 !important; font-size: 1.55rem !important; font-weight: 900 !important; opacity:1 !important; visibility:visible !important;
      box-shadow: 0 8px 26px rgba(8,78,48,.20), inset 0 1px 0 rgba(255,255,255,.9) !important;
      transition: all .2s ease !important; padding: 0 !important;
    }
    .st-key-detail_prev button:hover, .st-key-detail_next button:hover {
      transform: scale(1.08) !important; background: #0b7044 !important; color:white !important;
      box-shadow:0 12px 30px rgba(8,78,48,.28) !important;
    }
    .st-key-detail_prev button:disabled, .st-key-detail_next button:disabled { opacity:.65 !important; cursor:not-allowed !important; color:#0b7044 !important; }\n    .st-key-detail_prev button p, .st-key-detail_next button p { color:#0b7044 !important; opacity:1 !important; visibility:visible !important; font-weight:900 !important; margin:0 !important; }
    .st-key-detail_prev button p *, .st-key-detail_next button p * { color:#0b7044 !important; }
    .st-key-detail_prev button:hover p, .st-key-detail_next button:hover p,
    .st-key-detail_prev button:hover p *, .st-key-detail_next button:hover p * { color:white !important; }
    .st-key-detail_prev button:not(:hover), .st-key-detail_next button:not(:hover) { color:#0b7044 !important; }
    .st-key-detail_prev button:not(:hover) p, .st-key-detail_next button:not(:hover) p { color:#0b7044 !important; }
    .st-key-detail_prev button:not(:hover) p *, .st-key-detail_next button:not(:hover) p * { color:#0b7044 !important; }
    @media (max-width: 700px) {
      .st-key-detail_prev { left:.45rem !important; } .st-key-detail_next { right:.45rem !important; }
      .st-key-detail_prev, .st-key-detail_next, .st-key-detail_prev button, .st-key-detail_next button { width:46px !important; }
      .st-key-detail_prev button, .st-key-detail_next button { height:46px !important;min-height:46px !important; }
    }
    </style>
    """)
    left_nav,right_nav=st.columns(2)
    if left_nav.button("←",key="detail_prev",disabled=step<=1):
        st.session_state["detail_slider_step"]=step-1;st.rerun()
    if right_nav.button("→",key="detail_next",disabled=step>=steps):
        st.session_state["detail_slider_step"]=step+1;st.rerun()

    if step == 1:
        render_page_header("PROJEKT", project["title"], f'{project.get("location") or "Ort nicht angegeben"} · {submitted_at:%d.%m.%Y}')
        st.image(project["edited_png"], use_container_width=True)
        st.markdown(f'<div class="project-description-strip"><strong>{escape(project["description"])}</strong></div>',unsafe_allow_html=True)
        like_label = "Gefällt mir nicht mehr" if project["liked_by_viewer"] else "Gefällt mir"
        cols=st.columns([1,1])
        if cols[0].button(f'{like_label} · {project["like_count"]}',key=f"detail_like_{project_id}",use_container_width=True):
            try:
                toggle_like(project_id,voter_id,PROJECTS_DB,city=st.session_state.get("account_city", ""))
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.rerun()
        cols[1].button("Weiter: Standort",key=f"detail_next_1_{project_id}",use_container_width=True,on_click=lambda: st.session_state.update(detail_slider_step=2))
        st.stop()

    if step == 2:
        render_page_header("PROJEKT", "Standort", "Entdecke, wo die Idee umgesetzt werden könnte.")
        project_location=str(project.get("location","")).strip()
        if project_location:
            st.html(f'<div class="detail-hero"><strong>{escape(project_location)}</strong></div>')
            import pandas as pd
            from geopy.geocoders import Nominatim
            @st.cache_data(show_spinner=False)
            def geocode_project_detail(address):
                try:
                    point=Nominatim(user_agent="meine_stadt_meine_idee").geocode(address,timeout=8)
                    return (point.latitude,point.longitude) if point else None
                except Exception: return None
            coordinates=geocode_project_detail(project_location)
            if coordinates:
                st.map(pd.DataFrame([{"latitude":coordinates[0],"longitude":coordinates[1]}]),latitude="latitude",longitude="longitude",zoom=14,use_container_width=True)
            else: st.info("Der Standort konnte nicht auf der Karte gefunden werden.")
        else: st.info("Für dieses Projekt wurde kein Standort angegeben.")
        if st.button("Weiter: Auswertung",key=f"detail_next_2_{project_id}",use_container_width=True): st.session_state["detail_slider_step"]=3; st.rerun()
        st.stop()

    if step == 3:
        render_page_header("PROJEKT", "Die Veränderung", "Vergleiche den Ort vorher und nachher und entdecke die Auswertung.")
        render_comparison(project,f"detail_comparison_{project_id}")
        st.html(f'<div class="project-description-strip"><strong>{escape(_project_difference_text(project))}</strong><br>{escape(project["description"])}</div>')
        metric_columns=st.columns(len(EXPECTED_CLASSES))
        for column,label in zip(metric_columns,EXPECTED_CLASSES): column.metric(label,project["counts"].get(label,0))
        if project["items"]:
            with st.expander("Erkannte Objekte und Positionen"):
                for item in project["items"]:
                    st.write(f'{item["number"]}. {item["label"]} · Konfidenz {item["confidence"]:.0%} · {item["position"]} · {item["size"]}')
        if st.button("Weiter: Kommentare",key=f"detail_next_3_{project_id}",use_container_width=True): st.session_state["detail_slider_step"]=4; st.rerun()
        st.stop()

    if step == 4:
        render_page_header("PROJEKT", "Community", "Teile konstruktives Feedback und diskutiere die Idee.")
        st.subheader(f'Kommentare ({project["comment_count"]})')
        comments=load_comments(project_id,PROJECTS_DB)
        if comments:
            for comment in comments:
                comment_date=datetime.fromisoformat(comment["created_at"]).astimezone()
                st.markdown(f'**{escape(comment["author"])}** · {comment_date:%d.%m.%Y %H:%M}')
                st.write(comment["body"])
        else: st.caption("Noch keine Kommentare. Teile einen freundlichen und konstruktiven Gedanken.")
        error=st.session_state.pop("project_comment_error",None)
        if error: st.error(error)
        success_for=st.session_state.pop("project_comment_success",None)
        if success_for==project_id: st.success("Dein Kommentar wurde hinzugefügt.")
        author_key=f"comment_author_{project_id}"; body_key=f"comment_body_{project_id}"
        st.text_input("Name (optional)",key=author_key,max_chars=80)
        st.text_area("Kommentar",key=body_key,max_chars=2000,height=120)
        st.button("Kommentar hinzufügen",key=f"add_comment_{project_id}",on_click=_submit_comment,args=(project_id,voter_id,author_key,body_key))
        if st.button("Projektübersicht erneut ansehen",key=f"detail_restart_{project_id}",use_container_width=True): st.session_state["detail_slider_step"]=1; st.rerun()


def show_start_page(voter_id: str) -> None:
    render_page_header(
        "GEMEINSAM GESTALTEN",
        "Projektübersicht",
        "Klicke ein Projektbild an, um seine Reaktionen und den Entwurf zu entdecken.",
    )
    projects = load_projects(PROJECTS_DB, voter_id, city=st.session_state.get("account_city", ""))
    selected_id = st.query_params.get("projekt")
    if selected_id:
        selected = next((item for item in projects if item["id"] == selected_id), None)
        if selected is not None:
            show_project_details(selected, voter_id)
            return
        st.query_params.pop("projekt", None)

    if not projects:
        st.info("Es gibt noch keine Projekte. Wechsle zu „Eigene Projekte“, um einen Vorschlag einzureichen.")
        return

    st.html("""<div class="project-search-intro"><div class="project-search-symbol">⌕</div><div><div class="project-search-title">Finde deine Stadtidee</div><div class="project-search-subtitle">Suche nach einem Ort oder Platz in deiner Stadt.</div></div></div>""")
    location_query = st.text_input(
        "Projekte nach Ortsnamen suchen",
        placeholder="Zum Beispiel: Marktplatz oder Stadtpark",
        key="project_location_search",
    ).strip()
    if location_query:
        normalized_query = location_query.casefold()
        visible_projects = [
            project for project in projects
            if normalized_query in project["location"].casefold()
        ]
        project_word = "Projekt" if len(visible_projects) == 1 else "Projekte"
        st.caption(f'{len(visible_projects)} {project_word} für „{location_query}“')
    else:
        visible_projects = projects
        if visible_projects:
            render_projects_section_heading(len(visible_projects))

    if visible_projects:
        render_project_cards(visible_projects, voter_id)
    elif location_query:
        st.info(f'Für „{location_query}“ wurden keine Projekte gefunden.')


if st.session_state.pop("open_projects_after_submit", False):
    st.session_state["main_navigation"] = "Start"

# Project cards open through a normal browser link, which creates a fresh
# Streamlit session. Carry the anonymous browser identity in that link so the
# same visitor keeps the same like state when opening and leaving a project.
query_voter_id = st.query_params.get("voter")
if query_voter_id:
    try:
        st.session_state["project_voter_id"] = UUID(query_voter_id).hex
    except (ValueError, AttributeError, TypeError):
        st.query_params.pop("voter", None)
legacy_navigation = st.session_state.get("main_navigation")
if legacy_navigation == "Projektübersicht":
    st.session_state["main_navigation"] = "Start"
elif legacy_navigation == "Idee einreichen":
    st.session_state["main_navigation"] = "Eigene Projekte"
elif legacy_navigation == "Analyse":
    st.session_state["main_navigation"] = "Eigene Projekte"
if st.query_params.get("projekt"):
    # Keep the originating page selected while a project detail is open.
    return_page = st.query_params.get("zurueck", "Start")
    st.session_state["main_navigation"] = "Stadtkarte" if return_page == "Stadtkarte" else "Start"

with st.sidebar:
    st.html(
        "<div class='sidebar-brand'><div class='sidebar-brand-icon'>MS</div>"
        "<div>Meine Stadt,<br>meine Idee<small>GEMEINSAM GESTALTEN</small></div></div>"
    )
    st.caption(f"Angemeldet: {st.session_state.get('account_username', '')} · {st.session_state.get('account_city', '')}")
    if st.button("Abmelden", use_container_width=True):
        st.session_state.pop("account_username", None)
        st.session_state.pop("account_city", None)
        st.rerun()
    selected_page = st.radio(
        "Menü",
        ["Start", "Eigene Projekte", "Stadtkarte", "Profil"],
        key="main_navigation",
        format_func=lambda page: {
            "Start": "Start",
            "Eigene Projekte": "Eigene Projekte",
            "Stadtkarte": "Stadtkarte",
            "Profil": "Profil",
        }[page],
    )

if selected_page == "Profil":
    username = st.session_state.get("account_username", "")
    city = st.session_state.get("account_city", "")
    photo = get_profile_photo(username)
    render_page_header("MEIN BEREICH", "Dein Profil", "Verwalte deine Angaben und gestalte deinen persönlichen Auftritt.")

    @st.dialog("Profilbild ändern", width="small")
    def profile_photo_dialog():
        st.html("<div class='profile-dialog-intro'>Gestalte dein Stadt-Konto mit einem neuen Bild. Wähle ein Foto, das dich repräsentiert.</div>")
        dialog_upload = st.file_uploader("Neues Profilbild", type=["png", "jpg", "jpeg"], key="profile_dialog_upload")
        save_col, cancel_col = st.columns(2)
        if save_col.button("Bild speichern", key="profile_dialog_save", use_container_width=True, disabled=dialog_upload is None):
            try:
                profile_image = Image.open(dialog_upload).convert("RGB")
                profile_image.thumbnail((600, 600))
                buf = BytesIO()
                profile_image.save(buf, format="JPEG", quality=88)
                save_profile_photo(username, buf.getvalue())
                st.success("Profilbild gespeichert.")
                st.rerun()
            except Exception:
                st.error("Das Bild konnte nicht verarbeitet werden.")
        if cancel_col.button("Abbrechen", key="profile_dialog_cancel", use_container_width=True):
            st.rerun()

    with st.container(key="profile_hero_card"):
        avatar_col, identity_col = st.columns([1, 2.2], vertical_alignment="center")
        with avatar_col:
            with st.container(key="profile_avatar_panel"):
                if photo:
                    st.image(photo, width=220)
                else:
                    st.markdown("<div class='profile-avatar-placeholder'>MS</div>", unsafe_allow_html=True)
                if st.button("Profilbild ändern", key="profile_avatar_change", use_container_width=True):
                    profile_photo_dialog()
        with identity_col:
            st.html("<div class='profile-kicker'>DEIN STADT-KONTO</div>")
            st.markdown(f"<div class='profile-display-name'>{escape(username)}</div>", unsafe_allow_html=True)
            st.html("<div class='profile-status-pill'>Mit deiner Stadt verbunden</div>")
            attribute_name_col, attribute_city_col = st.columns(2)
            with attribute_name_col:
                st.html("<div class='profile-attribute-label'>BENUTZERNAME</div>")
                st.markdown(f"<div class='profile-attribute-value'>{escape(username)}</div>", unsafe_allow_html=True)
            with attribute_city_col:
                st.html("<div class='profile-attribute-label'>WOHNSTADT</div>")
                st.markdown(f"<div class='profile-attribute-value'>{escape(city)}</div>", unsafe_allow_html=True)
            st.caption("Dein Profil ist der Ausgangspunkt für deine Ideen in der Stadt.")
            with st.container(border=True):
                st.markdown("**ⓘ Über die App & KI-Transparenz**")
                st.caption("Diese Anwendung wurde mit Unterstützung künstlicher Intelligenz (KI) entwickelt.")
                st.markdown("**Verwendetes KI-Modell:** OpenAI CLIP ViT-Base-Patch32")
                st.code("openai/clip-vit-base-patch32", language="text")
                st.caption("Das Modell wird über Hugging Face geladen und vergleicht die Zeichnungen mit den vorgesehenen Stadtkategorien.")
    st.stop()

if selected_page == "Stadtkarte":
    map_open_project_id = st.query_params.get("projekt")
    if map_open_project_id:
        map_voter_id = st.session_state.setdefault("project_voter_id", uuid4().hex)
        map_detail_projects = load_projects(
            PROJECTS_DB,
            map_voter_id,
            city=st.session_state.get("account_city", ""),
        )
        map_detail_project = next(
            (item for item in map_detail_projects if item["id"] == map_open_project_id),
            None,
        )
        if map_detail_project is not None:
            show_project_details(map_detail_project, map_voter_id)
            st.stop()
        st.query_params.pop("projekt", None)
        st.query_params.pop("zurueck", None)
    render_page_header("GEMEINSAM GESTALTEN", "Stadtkarte", "Entdecke eingereichte Ideen an ihren konkreten Orten.")
    projects_for_map = load_projects(PROJECTS_DB, city=st.session_state.get("account_city", ""))
    if not projects_for_map:
        st.info("Noch keine Projekte vorhanden.")
    else:
        from geopy.geocoders import Nominatim
        import folium
        from streamlit_folium import st_folium

        @st.cache_data(show_spinner=False)
        def geocode_city_location(address):
            try:
                geolocator = Nominatim(user_agent="meine_stadt_meine_idee_app")
                point = geolocator.geocode(address, timeout=12, country_codes="de", exactly_one=True)
                return (point.latitude, point.longitude) if point else None
            except Exception:
                return None

        city_name = str(st.session_state.get("account_city", "")).strip()
        city_query = f"{city_name}, Deutschland" if city_name else ""
        city_coordinates = geocode_city_location(city_query) if city_query else None

        st.markdown("#### Projekte auf der Karte")
        st.caption("Wähle eine Markierung aus. Das zugehörige Projekt erscheint anschließend unter der Karte.")

        map_categories = {
            "Grün & Natur": {
                "color": "#00E676",
                "objects": {"Bäume", "Beete", "Blumenbeete", "Grünflächen"},
            },
            "Aufenthalt": {
                "color": "#FF6D00",
                "objects": {"Bänke"},
            },
            "Verkehr": {
                "color": "#00B0FF",
                "objects": {"Ampeln", "Ampel", "Fahrräder", "Fahrrad", "Verkehr"},
            },
            "Stadtgestaltung": {
                "color": "#D500F9",
                "objects": {"Straßenbeleuchtung", "Gebäude & Brücken", "Stadtinfrastruktur"},
            },
            "Gemischte Idee": {
                "color": "#FF1744",
                "objects": set(),
            },
        }

        def categorize_project(project):
            active = {label for label, amount in project.get("counts", {}).items() if int(amount) > 0}
            matches = [name for name, spec in map_categories.items() if active & spec["objects"]]
            if len(matches) > 1:
                return "Gemischte Idee", map_categories["Gemischte Idee"]["color"]
            if matches:
                category = matches[0]
                return category, map_categories[category]["color"]
            return "Andere Idee", "#FFEA00"

        legend_items = [
            ("#00E676", "Grün & Natur"),
            ("#FF6D00", "Aufenthalt"),
            ("#00B0FF", "Verkehr"),
            ("#D500F9", "Stadtgestaltung"),
            ("#FF1744", "Gemischte Idee"),
            ("#FFEA00", "Andere Idee"),
        ]
        st.html('<div class="city-map-legend">'+''.join(f'<span class="city-map-legend-item"><i style="background:{color}"></i>{label}</span>' for color,label in legend_items)+'</div>')

        mapped, unmapped = [], []
        city_suffix = f"{city_name}, Deutschland" if city_name else "Deutschland"
        with st.spinner("Projektorte werden präzise gesucht …"):
            for project in projects_for_map:
                address = str(project.get("location", "")).strip()
                category, marker_color = categorize_project(project)
                if not address:
                    unmapped.append(project)
                    continue
                geocode_query = f"{address}, {city_suffix}" if city_name.casefold() not in address.casefold() else f"{address}, Deutschland"
                coordinates = geocode_city_location(geocode_query)
                if coordinates:
                    mapped.append({
                        "id": project["id"],
                        "latitude": coordinates[0],
                        "longitude": coordinates[1],
                        "title": project["title"],
                        "location": address,
                        "category": category,
                        "color": marker_color,
                    })
                else:
                    unmapped.append(project)

        if city_coordinates:
            # Restore the original OpenStreetMap basemap and its restrained
            # grayscale treatment. The CSS is injected into Folium's iframe;
            # filtering the whole tile pane preserves the original map style.
            city_map = folium.Map(
                location=city_coordinates,
                zoom_start=13,
                tiles="OpenStreetMap",
                control_scale=True,
            )
            from branca.element import Element
            city_map.get_root().header.add_child(Element("""
                <style>
                    .leaflet-tile-pane {
                        filter: grayscale(0.75) saturate(0.35)
                                contrast(0.90) brightness(1.04);
                    }
                </style>
            """))
            # Combine projects with identical coordinates into one clickable marker.
            grouped_points = {}
            for point in mapped:
                coordinate_key = (round(point["latitude"], 6), round(point["longitude"], 6))
                grouped_points.setdefault(coordinate_key, []).append(point)

            for coordinate_key, location_points in grouped_points.items():
                project_ids = [str(point["id"]) for point in location_points]
                distinct_colors = list(dict.fromkeys(point["color"] for point in location_points))
                marker_color = distinct_colors[0]
                marker_title = (
                    f'{len(location_points)} Projekte an diesem Ort'
                    if len(location_points) > 1
                    else location_points[0]["title"]
                )
                if len(location_points) > 1 and len(distinct_colors) > 1:
                    segments = ", ".join(
                        f"{color} {index * 100 / len(distinct_colors):.1f}% {(index + 1) * 100 / len(distinct_colors):.1f}%"
                        for index, color in enumerate(distinct_colors)
                    )
                    marker_icon = folium.DivIcon(
                        icon_size=(28, 28),
                        icon_anchor=(14, 14),
                        html=(
                            '<div style="width:25px;height:25px;border:3px solid white;'
                            'border-radius:50%;box-shadow:0 1px 7px #222;'
                            f'background:conic-gradient({segments});"></div>'
                        ),
                    )
                    folium.Marker(
                        location=[coordinate_key[0], coordinate_key[1]],
                        icon=marker_icon,
                        tooltip=marker_title,
                        popup=folium.Popup("||".join(project_ids), parse_html=False),
                    ).add_to(city_map)
                else:
                    folium.CircleMarker(
                        location=[coordinate_key[0], coordinate_key[1]],
                        radius=10 if len(location_points) > 1 else 9,
                        color=marker_color,
                        fill=True,
                        fill_color=marker_color,
                        fill_opacity=0.96,
                        tooltip=marker_title,
                        popup=folium.Popup("||".join(project_ids), parse_html=False),
                    ).add_to(city_map)

            map_result = st_folium(
                city_map,
                height=500,
                use_container_width=True,
                returned_objects=["last_object_clicked_popup"],
                key="city_projects_map",
            )
            clicked_popup = (map_result or {}).get("last_object_clicked_popup")
            valid_project_ids = {str(project["id"]) for project in projects_for_map}
            if clicked_popup:
                clicked_ids = [
                    project_id for project_id in str(clicked_popup).split("||")
                    if project_id in valid_project_ids
                ]
                if clicked_ids:
                    st.session_state["selected_map_project_ids"] = clicked_ids

            selected_map_ids = st.session_state.get("selected_map_project_ids", [])
            selected_map_projects = [
                project for project in projects_for_map
                if str(project["id"]) in selected_map_ids
            ]
            if selected_map_projects:
                st.markdown(
                    "#### Projekte an diesem Ort"
                    if len(selected_map_projects) > 1
                    else "#### Ausgewähltes Projekt"
                )
                for project_index, selected_map_project in enumerate(selected_map_projects):
                    with st.container(border=True):
                        image_col, details_col = st.columns([1, 2], vertical_alignment="center")
                        with image_col:
                            st.image(selected_map_project["edited_png"], use_container_width=True)
                        with details_col:
                            st.markdown(f'**{escape(selected_map_project["title"])}**')
                            st.caption(selected_map_project.get("location") or "Ort nicht angegeben")
                            st.write(selected_map_project["description"])
                            st.caption(
                                f'{selected_map_project["like_count"]} Unterstützungen · '
                                f'{selected_map_project["comment_count"]} Kommentare'
                            )
                            if st.button(
                                "Projekt öffnen",
                                key=f"open_selected_map_project_{selected_map_project['id']}",
                                use_container_width=True,
                            ):
                                st.query_params["projekt"] = selected_map_project["id"]
                                st.query_params["zurueck"] = "Stadtkarte"
                                # Preserve the map as the return destination for this detail view.
                                st.rerun()
            else:
                st.caption("Klicke auf eine Projektmarkierung, um die zugehörige Idee hier anzuzeigen.")
        else:
            st.info("Deine Wohnstadt konnte nicht geortet werden. Bitte prüfe sie im Profil.")

        if mapped:
            st.caption(f"{len(mapped)} Projekte korrekt geortet · {len(projects_for_map)} Projekte in deiner Stadt")
        elif projects_for_map:
            st.info("Es konnten keine Projektorte geortet werden. Bitte gib im Projekt eine Straße, einen Platz oder eine Hausnummer an.")
        if unmapped:
            st.caption(f"{len(unmapped)} Projekt(e) konnten nicht geortet werden und haben deshalb keine Kartenmarkierung.")
    st.stop()

if selected_page == "Start":
    voter_id = st.session_state.setdefault("project_voter_id", uuid4().hex)
    show_start_page(voter_id)
    st.stop()

if st.query_params.get("projekt"):
    st.query_params.pop("projekt", None)

render_editor_page_header()

# Manage projects submitted by the signed-in account.
own_projects = load_projects(PROJECTS_DB, city=st.session_state.get("account_city", ""))
own_projects = [
    project for project in own_projects
    if str(project.get("author", "")).strip().lower()
    == str(st.session_state.get("account_username", "")).strip().lower()
]

st.html("""
<style>
div[class*="st-key-toggle_project_management"] button,
div[class*="st-key-delete_project_action_"] button {
  background:linear-gradient(115deg,#075b3b 0%,#0b7044 58%,#168354 100%) !important;
  color:#fff !important;border:1px solid rgba(255,255,255,.2) !important;
  border-radius:14px !important;font-weight:750 !important;
  box-shadow:0 7px 18px rgba(8,78,48,.16),inset 0 1px 0 rgba(255,255,255,.18) !important;
  transition:transform .18s ease,box-shadow .18s ease,filter .18s ease !important;
  min-height:2.8rem !important;
}
div[class*="st-key-toggle_project_management"] button:hover,
div[class*="st-key-delete_project_action_"] button:hover {
  filter:brightness(1.08) !important;transform:translateY(-1px) !important;
  box-shadow:0 10px 22px rgba(8,78,48,.23) !important;
}
.project-management-card {
  background:linear-gradient(135deg,#ffffff 0%,#f0f8f3 100%);
  border:1px solid #d5e9dc;border-radius:16px;padding:1rem 1.1rem;
  margin:.55rem 0;box-shadow:0 4px 14px rgba(8,78,48,.06);
}
.project-management-title {color:#075b3b;font-weight:750;font-size:1.02rem}
.project-management-location {color:#62766a;font-size:.88rem;margin-top:.2rem}
</style>
""")

if st.button(
    "✦  Projekte verwalten",
    key="toggle_project_management",
    type="primary",
    use_container_width=True,
):
    st.session_state["project_management_open"] = not st.session_state.get("project_management_open", False)
    # Never reopen a previously dismissed creation wizard when managing projects.
    st.session_state["project_creation_dialog_open"] = False
    st.rerun()

if st.session_state.get("project_management_open", False):
    if not own_projects:
        st.info("Du hast noch keine Projekte eingereicht.")
    else:
        st.caption("Hier findest du deine eingereichten Projekte. Du kannst jedes Projekt einzeln löschen.")
        for project in own_projects:
            with st.container():
                st.markdown(
                    f"<div class='project-management-card'>"
                    f"<div class='project-management-title'>{escape(project['title'])}</div>"
                    f"<div class='project-management-location'>{escape(project.get('location') or 'Ort nicht angegeben')}</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
                if st.button(
                    "Projekt löschen",
                    key="delete_project_action_" + project["id"],
                    use_container_width=True,
                    type="primary",
                ):
                    st.session_state["delete_project_confirm_id"] = project["id"]
                    st.rerun()

if st.session_state.get("project_delete_success"):
    st.success("Das Projekt wurde erfolgreich gelöscht.")
    st.session_state.pop("project_delete_success", None)

pending_delete_id = st.session_state.get("delete_project_confirm_id")
if pending_delete_id:
    pending_project = next((p for p in own_projects if p["id"] == pending_delete_id), None)

    @st.dialog("Projekt löschen", width="small")
    def confirm_project_deletion():
        st.markdown("Möchtest du dieses Projekt wirklich dauerhaft löschen?")
        if pending_project:
            st.markdown(f"**{escape(pending_project['title'])}**")
        confirm_col, cancel_col = st.columns(2)
        if confirm_col.button("Projekt endgültig löschen", key="confirm_project_delete_final", type="primary", use_container_width=True):
            deleted = delete_project(
                pending_delete_id,
                st.session_state.get("account_username", ""),
                PROJECTS_DB,
            )
            st.session_state.pop("delete_project_confirm_id", None)
            if deleted:
                st.session_state["project_delete_success"] = True
                st.rerun()
            st.error("Das Projekt konnte nicht gelöscht werden.")
        if cancel_col.button("Abbrechen", key="cancel_project_delete_final", use_container_width=True):
            st.session_state.pop("delete_project_confirm_id", None)
            st.rerun()

    confirm_project_deletion()

st.markdown("### Projekt erstellen")
if st.button("Projekt erstellen", key="launch_project_creation", use_container_width=True):
    st.session_state["project_management_open"] = False
    st.session_state["project_creation_dialog_open"] = True

if st.session_state.get("project_creation_dialog_open"):
    @st.dialog("Projekt erstellen", width="large")
    def project_creation_dialog():
        # Five-step wizard with separate analysis and publishing slides. State survives reruns.
        slide = int(st.session_state.get("editor_slide", 1))
        slide = min(5, max(1, slide))
        def move_slide(target):
            st.session_state["editor_slide"] = target
            st.rerun()
        
        st.html("""
        <style>
        .editor-slide { animation: slideIn .32s ease both; }
        [data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"] { animation: slideIn .32s ease both; }
        @keyframes slideIn { from {opacity:0; transform:translateX(32px)} to {opacity:1; transform:translateX(0)} }
        .wizard-dots { display:flex; justify-content:center; gap:12px; margin:1.2rem 0 .4rem; }
        .wizard-dot { width:12px;height:12px;border-radius:50%;background:#d6e3da;box-shadow:0 0 0 3px #edf4ef; }
        .wizard-dot.active { background:#0b7044;box-shadow:0 0 0 4px #dceee2; }
        .wizard-dot.done { background:#73a987; }

        /* Anchor the widget itself, not its half-width Streamlit column. */
        div[class*="st-key-wizard_nav_prev"] { left: max(1.15rem, calc((100vw - 1200px) / 2 - 380px)) !important; right:auto !important; }
        div[class*="st-key-wizard_nav_next"] { right: max(1.15rem, calc((100vw - 1200px) / 2 - 380px)) !important; left:auto !important; }
        div[class*="st-key-detail_prev"] { left: max(1.15rem, calc((100vw - 1200px) / 2 - 380px)) !important; right:auto !important; }
        div[class*="st-key-detail_next"] { right: max(1.15rem, calc((100vw - 1200px) / 2 - 380px)) !important; left:auto !important; }
        @media (max-width:700px) {
          div[class*="st-key-wizard_nav_prev"], div[class*="st-key-detail_prev"] { left:.45rem !important; }
          div[class*="st-key-wizard_nav_next"], div[class*="st-key-detail_next"] { right:.45rem !important; }
        }
        </style>
        """)
        st.caption(f"Schritt {slide} von 5")
        st.html('<div class="wizard-dots">'+''.join(f'<span class="wizard-dot {"active" if i==slide else "done" if i<slide else ""}"></span>' for i in range(1,6))+'</div>')
        
        # Floating circular wizard navigation arrows
        st.html("""
        <style>
        .st-key-wizard_nav_prev:has(button:disabled), .st-key-wizard_nav_next:has(button:disabled) { display:none !important; }
        .st-key-wizard_nav_prev, .st-key-wizard_nav_next {
          position: fixed !important; top: 50vh !important; transform: translateY(-50%) !important;
          z-index: 9999 !important; width: 58px !important;
        }
        .st-key-wizard_nav_prev { left: -76px !important; }
        .st-key-wizard_nav_next { right: -76px !important; }
        .st-key-wizard_nav_prev button, .st-key-wizard_nav_next button {
          width: 58px !important; height: 58px !important; min-height: 58px !important;
          border-radius: 50% !important; border: 1px solid rgba(15,105,66,.22) !important;
          background: linear-gradient(145deg,#ffffff,#e5f3ea) !important;
          color: #0b7044 !important; font-size: 1.55rem !important; font-weight: 900 !important; opacity:1 !important; visibility:visible !important;
          box-shadow: 0 8px 26px rgba(8,78,48,.20), inset 0 1px 0 rgba(255,255,255,.9) !important;
          transition: all .2s ease !important; padding: 0 !important;
        }
        .st-key-wizard_nav_prev button:hover, .st-key-wizard_nav_next button:hover {
          transform: scale(1.08) !important; background: #0b7044 !important; color:white !important;
          box-shadow:0 12px 30px rgba(8,78,48,.28) !important;
        }
        .st-key-wizard_nav_prev button:disabled, .st-key-wizard_nav_next button:disabled { opacity:.65 !important; cursor:not-allowed !important; color:#0b7044 !important; }
        .st-key-wizard_nav_prev button p, .st-key-wizard_nav_next button p { color:#0b7044 !important; opacity:1 !important; visibility:visible !important; font-weight:900 !important; margin:0 !important; }
        .st-key-wizard_nav_prev button p *, .st-key-wizard_nav_next button p * { color:#0b7044 !important; }
        .st-key-wizard_nav_prev button:hover p, .st-key-wizard_nav_next button:hover p,
        .st-key-wizard_nav_prev button:hover p *, .st-key-wizard_nav_next button:hover p * { color:white !important; }
        .st-key-wizard_nav_prev button:not(:hover), .st-key-wizard_nav_next button:not(:hover) { color:#0b7044 !important; }
        .st-key-wizard_nav_prev button:not(:hover) p, .st-key-wizard_nav_next button:not(:hover) p { color:#0b7044 !important; }
        .st-key-wizard_nav_prev button:not(:hover) p *, .st-key-wizard_nav_next button:not(:hover) p * { color:#0b7044 !important; }
        @media (max-width: 700px) {
          .st-key-wizard_nav_prev { left: -76px !important; }
          .st-key-wizard_nav_prev, .st-key-wizard_nav_next, .st-key-wizard_nav_prev button, .st-key-wizard_nav_next button { width:46px !important; }
          .st-key-wizard_nav_prev button, .st-key-wizard_nav_next button { height:46px !important;min-height:46px !important; }
        }</style>
        """)
        nav_prev, nav_next = st.columns(2)
        with nav_prev:
            if st.button("←", key="wizard_nav_prev", disabled=slide <= 1, help="Eine Slide zurück"):
                move_slide(slide - 1)
        with nav_next:
            if st.button("→", key="wizard_nav_next", disabled=slide >= 5, help="Eine Slide weiter"):
                move_slide(slide + 1)
        
        
        @st.cache_resource(show_spinner="Hugging-Face-Modell wird geladen …")
        def cached_clip_model():
            return load_model()
        
        # Slide 1: photo selection
        if slide == 1:
            with st.container(border=True, key="upload_panel"):
                render_editor_step("01", "Foto hochladen", "Wähle ein Bild deines Ortes aus oder nimm direkt ein Foto auf.")
                image_source = st.radio("Bildquelle", ["Datei hochladen", "Foto aufnehmen"], horizontal=True, key=f"new_editor_source_{st.session_state.get('wizard_reset_n',0)}")
                uploaded = st.file_uploader("Foto auswählen", type=["png","jpg","jpeg","webp"], key=f"new_editor_upload_{st.session_state.get('wizard_reset_n',0)}") if image_source=="Datei hochladen" else st.camera_input("Foto aufnehmen", key=f"new_editor_camera_{st.session_state.get('wizard_reset_n',0)}")
                if uploaded:
                    st.image(uploaded, caption="Ausgewähltes Foto", use_container_width=True)
            if uploaded is not None:
                st.session_state["wizard_upload_bytes"] = uploaded.getvalue()
                st.session_state["wizard_upload_name"] = getattr(uploaded, "name", "foto")
                if st.button("Weiter zum Ort", use_container_width=True):
                    st.session_state["editor_slide"]=2
                    st.rerun()
            else:
                st.caption("Wähle zunächst ein Foto, um fortzufahren.")
            st.stop()
        
        uploaded = st.session_state.get("wizard_upload_bytes")
        # Use a persisted byte copy, independent of the uploader widget state across reruns.
        if uploaded is None:
            st.warning("Bitte zuerst auf Schritt 1 ein Foto auswählen.")
            if st.button("Zurück zu Foto", use_container_width=True): move_slide(1)
            st.stop()
        
        try:
            original_image = ImageOps.exif_transpose(Image.open(BytesIO(uploaded))).convert("RGB")
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            st.error(f"Das Bild konnte nicht geöffnet werden. ({exc})")
            if st.button("Foto neu auswählen"): move_slide(1)
            st.stop()
        
        # Prepare the canvas image consistently for drawing and the later analysis slide.
        canvas_image, canvas_width, canvas_height = prepare_for_canvas(original_image)
        original_array = np.asarray(canvas_image)
        
        # Slide 3: drawing
        if slide == 2:
            render_editor_step("02", "Deine Idee einzeichnen", "Markiere die Ergänzungen direkt im Foto. Wähle dein Werkzeug rechts neben der Zeichenfläche.")
            tool_map={"Stift":"freedraw","Marker":"freedraw","Radierer":"freedraw","Linie":"line","Rechteck":"rect","Kreis":"circle"}
            tool_icons={"Stift":"✏️","Marker":"🖍️","Radierer":"🧽","Linie":"／","Rechteck":"▭","Kreis":"◯"}
            if st.session_state.get("new_editor_tool") not in tool_map:
                st.session_state["new_editor_tool"]="Stift"
            canvas_col, toolbar_col = st.columns([4.2,1.15], gap="medium")
            tool=st.session_state.get("new_editor_tool","Stift")
            canvas_key=sha256(uploaded).hexdigest()[:16]
            drawing_key=f"city_canvas_{canvas_key}_{st.session_state.get('new_editor_reset_n',0)}"
            pending_drawing=st.session_state.get("wizard_drawing_initial")
            canvas_color = st.session_state.get("new_editor_color","#e53935")
            if tool == "Marker":
                canvas_color = f"rgba({int(canvas_color[1:3],16)},{int(canvas_color[3:5],16)},{int(canvas_color[5:7],16)},0.38)"
            elif tool == "Radierer":
                # Keep the temporary stroke almost invisible; it becomes a
                # fully opaque destination-out path as soon as it is sent.
                canvas_color = "rgba(0,0,0,0.02)"
            with canvas_col:
                canvas_result=photo_canvas(background_image=canvas_image,fill_color="rgba(0,0,0,0)",stroke_width=st.session_state.get("new_editor_stroke",8),stroke_color=canvas_color,update_streamlit=True,height=canvas_height,width=canvas_width,drawing_mode=tool_map[tool],key=drawing_key,initial_drawing=pending_drawing)
                restore_target = st.session_state.get("wizard_drawing_restore_target")
                restore_acknowledged = st.session_state.get("wizard_drawing_restore_acknowledged", False)
                restore_ready = restore_target is None
                if canvas_result.json_data is not None:
                    incoming = canvas_result.json_data
                    incoming_key = json.dumps(incoming, sort_keys=True)
                    incoming_objects = incoming.get("objects", []) if isinstance(incoming, dict) else []
                    if tool == "Radierer":
                        previous = st.session_state.get("wizard_drawing_latest")
                        previous_objects = previous.get("objects", []) if isinstance(previous, dict) else []
                        # Switching tools causes a rerun with the already-existing
                        # paths. Ignore that first payload; it is not an eraser stroke.
                        if st.session_state.pop("wizard_eraser_arming", False):
                            if len(incoming_objects) >= len(previous_objects):
                                st.session_state["wizard_drawing_latest"] = incoming
                        else:
                            # Only accept a genuinely appended path when every older
                            # object matches. This prevents an existing last stroke
                            # from being mistaken for the new eraser gesture.
                            # Fabric.js can normalize existing objects when it reloads
                            # destination-out paths. Comparing full JSON here makes every
                            # subsequent eraser gesture look invalid. A real new gesture is
                            # appended as one additional path; keep all prior objects intact.
                            prefix_matches = (
                                len(incoming_objects) == len(previous_objects) + 1
                                and all(
                                    isinstance(obj, dict) for obj in incoming_objects[:len(previous_objects)]
                                )
                                and isinstance(incoming_objects[-1], dict)
                                and incoming_objects[-1].get("type", "").lower() == "path"
                            )
                            if prefix_matches:
                                eraser_path = dict(incoming_objects[-1])
                                if eraser_path.get("type", "").lower() == "path" and eraser_path.get("globalCompositeOperation") != "destination-out":
                                    erased_drawing = dict(incoming)
                                    erased_objects = list(incoming_objects)
                                    eraser_path["stroke"] = "#000000"
                                    eraser_path["globalCompositeOperation"] = "destination-out"
                                    eraser_path["selectable"] = False
                                    eraser_path["evented"] = False
                                    erased_objects[-1] = eraser_path
                                    erased_drawing["objects"] = erased_objects
                                    st.session_state["wizard_drawing_initial"] = erased_drawing
                                    st.session_state["wizard_drawing_latest"] = erased_drawing
                                    st.session_state["wizard_drawing_restore_target"] = json.dumps(erased_drawing, sort_keys=True)
                                    st.session_state["wizard_drawing_restore_acknowledged"] = False
                                    # Keep the same component key. Changing it
                                    # remounts the canvas as a first load, where
                                    # drawable-canvas intentionally sends no PNG.
                                    # Updating initial_drawing on the existing
                                    # instance triggers a fresh rendered PNG.
                                    st.rerun()
                    if restore_target is not None:
                        target_data = json.loads(restore_target)
                        target_objects = list(target_data.get("objects", []))
                        target_count = len(target_objects)
                        # Fabric normalizes serialized object properties when
                        # loading initial_drawing (for example default origins,
                        # path offsets and background fields). Comparing the whole
                        # JSON string can therefore fail forever even though the
                        # restored canvas is already visible. The object count is
                        # stable here: our eraser replaces no object and appends
                        # exactly one destination-out path.
                        if len(incoming_objects) >= target_count:
                            st.session_state["wizard_drawing_restore_acknowledged"] = True
                            st.session_state["wizard_drawing_latest"] = incoming
                            restore_ready = True
                        elif restore_acknowledged and len(incoming_objects) > target_count:
                            # Ignore delayed reports that still contain the object just
                            # undone. Preserve the restored objects and accept only new ones.
                            removed_key = st.session_state.get("wizard_drawing_removed_object")
                            additions = incoming_objects[target_count:]
                            fresh_additions = [
                                obj for obj in additions
                                if json.dumps(obj, sort_keys=True) != removed_key
                            ]
                            if fresh_additions:
                                merged = dict(incoming)
                                merged["objects"] = target_objects + fresh_additions
                                st.session_state.pop("wizard_drawing_restore_target", None)
                                st.session_state.pop("wizard_drawing_restore_acknowledged", None)
                                st.session_state.pop("wizard_drawing_removed_object", None)
                                st.session_state["wizard_drawing_latest"] = merged
                            else:
                                st.session_state["wizard_drawing_latest"] = target_data
                    else:
                        # Do not let delayed/empty component responses overwrite a
                        # newer drawing snapshot. Explicit undo/clear actions handle
                        # intentional object removal themselves.
                        saved = st.session_state.get("wizard_drawing_latest")
                        saved_objects = saved.get("objects", []) if isinstance(saved, dict) else []
                        if len(incoming_objects) >= len(saved_objects):
                            st.session_state["wizard_drawing_latest"] = incoming
            with toolbar_col:
                st.markdown("#### Werkzeuge")
                for tool_name in tool_map:
                    selected = st.session_state.get("new_editor_tool","Stift") == tool_name
                    if st.button(f"{tool_icons[tool_name]}  {tool_name}", key=f"tool_pick_{tool_name}", use_container_width=True, type="primary" if selected else "secondary"):
                        previous_tool = st.session_state.get("new_editor_tool", "Stift")
                        st.session_state["new_editor_tool"] = tool_name
                        if tool_name == "Radierer" and previous_tool != "Radierer":
                            st.session_state["wizard_eraser_arming"] = True
                        elif tool_name != "Radierer":
                            st.session_state.pop("wizard_eraser_arming", None)
                        st.rerun()
                st.divider()
                stroke=st.slider("Radierergröße" if tool == "Radierer" else "Strichbreite",2,40,8,key="new_editor_stroke")
                if tool == "Radierer":
                    st.caption("Ziehe über gemalte Stellen. Der Radierer gibt dort das Originalfoto frei.")
                else:
                    color=st.color_picker("Farbe","#e53935",key="new_editor_color")
                if st.button("⌫  Alles löschen",key="new_editor_reset",use_container_width=True):
                    st.session_state["wizard_drawing_initial"] = {"version":"4.4.0","objects":[]}
                    st.session_state["wizard_drawing_latest"] = {"version":"4.4.0","objects":[]}
                    st.session_state["wizard_drawing_restore_target"] = json.dumps({"version":"4.4.0","objects":[]}, sort_keys=True)
                    st.session_state["wizard_drawing_restore_acknowledged"] = False
                    st.session_state.pop("wizard_drawing_removed_object", None)
                    st.session_state.pop("wizard_drawing_history", None)
                    st.session_state["new_editor_reset_n"] = st.session_state.get("new_editor_reset_n",0)+1
                    st.rerun()
            if restore_ready and canvas_result.image_data is not None:
                canvas_rgba=np.asarray(canvas_result.image_data,dtype=np.uint8)
                try:
                    # image_data is the PNG rendered by Fabric.js itself.
                    # It already includes destination-out eraser compositing, so
                    # use these exact visible pixels as the sole source of truth.
                    composite=composite_canvas(original_array,canvas_rgba)
                    boxes=find_drawings(original_array,composite)
                    st.session_state["wizard_canvas_rgba"]=canvas_rgba
                    st.session_state["wizard_composite"]=composite
                    st.session_state["wizard_boxes"]=boxes
                except (ValueError,cv2.error) as exc: st.error(f"Zeichnung konnte nicht verarbeitet werden: {exc}")
            back_col,next_col=st.columns(2)
            if back_col.button("Zurück zum Foto",use_container_width=True): move_slide(1)
            if next_col.button("Weiter zu den Details",use_container_width=True):
                # Freeze exactly the canvas state visible at the moment the user
                # continues. Do not rely on a snapshot created by an earlier rerun.
                try:
                    # Never fall back to a snapshot from before the latest eraser
                    # restore. That would resurrect strokes which are no longer
                    # visible. The component must have acknowledged the current
                    # drawing JSON and supplied its matching rendered PNG.
                    current_image_data = canvas_result.image_data if restore_ready else None
                    if current_image_data is None:
                        st.error("Die aktuelle Zeichenfläche wird noch synchronisiert. Bitte warte kurz und klicke erneut auf Weiter.")
                    else:
                        final_canvas_rgba = np.asarray(current_image_data, dtype=np.uint8).copy()
                        final_drawing = st.session_state.get("wizard_drawing_latest") or {}
                        # Do not approximate eraser geometry in Python. This
                        # buffer is Fabric's actual rendered canvas at Continue.
                        final_composite = composite_canvas(original_array, final_canvas_rgba)
                        final_boxes = find_drawings(original_array, final_composite)
                        if not final_boxes:
                            st.error("Bitte zeichne mindestens eine sichtbare Ergänzung ein.")
                        else:
                            st.session_state["wizard_canvas_rgba"] = final_canvas_rgba
                            st.session_state["wizard_composite"] = final_composite
                            st.session_state["wizard_boxes"] = final_boxes
                            st.session_state["wizard_drawing_final"] = final_drawing
                            move_slide(3)
                except (ValueError, cv2.error, TypeError) as exc:
                    st.error(f"Zeichnung konnte nicht übernommen werden: {exc}")
            st.stop()
        
        # Slide 3: project details
        if slide == 3:
            # Initialize widget keys only before the widgets are instantiated.
            if "wizard_location_input" not in st.session_state:
                st.session_state["wizard_location_input"] = st.session_state.get("wizard_location", "")
            if "wizard_date_input" not in st.session_state:
                st.session_state["wizard_date_input"] = st.session_state.get("wizard_date", datetime.now().date())
            with st.container(border=True, key="upload_panel"):
                render_editor_step("03", "Ort und Details", "Gib die genaue Adresse oder einen möglichst präzisen Ort an, damit dein Projekt auf der Stadtkarte erscheint.")
                location_input = st.text_input("Genauer Ort (Straße, Hausnummer und Stadt)", placeholder="Zum Beispiel: Musterstraße 1, Lübeck", help="Eine möglichst genaue Adresse hilft dabei, dein Projekt auf der Stadtkarte zu markieren.", max_chars=120, key="wizard_location_input")
                date_input = st.date_input("Datum", key="wizard_date_input")
                st.caption("Das Datum wird in der Projektbeschreibung mitgeführt.")
                back_col, next_col = st.columns(2)
                if back_col.button("Zurück zur Zeichnung", use_container_width=True): move_slide(2)
                if next_col.button("Weiter zur Analyse", use_container_width=True):
                    location_to_save = str(st.session_state.get("wizard_location_input", "")).strip()
                    if not location_to_save:
                        st.error("Bitte gib einen Ortsnamen ein.")
                    else:
                        try:
                            validate_project_city(location_to_save, st.session_state.get("account_city", ""))
                        except ValueError as exc:
                            st.error(str(exc))
                        else:
                            # Only continue when the address resolves to the city saved at registration.
                            st.session_state["wizard_location"] = location_to_save
                            st.session_state["wizard_date"] = st.session_state.get("wizard_date_input", datetime.now().date())
                            st.session_state["editor_slide"] = 4
                            st.rerun()
            st.stop()
        
        location_name = str(st.session_state.get("wizard_location") or st.session_state.get("wizard_location_input") or "").strip()
        project_date = st.session_state.get("wizard_date") or st.session_state.get("wizard_date_input") or datetime.now().date()
        
        # Slide 4: analysis and publishing
        canvas_rgba=st.session_state.get("wizard_canvas_rgba")
        composite=st.session_state.get("wizard_composite")
        boxes=st.session_state.get("wizard_boxes",[])
        if canvas_rgba is None or composite is None or not boxes:
            st.info("Bitte erst auf Schritt 3 zeichnen.")
            if st.button("Zur Zeichenfläche"): move_slide(2)
            st.stop()
        with st.container(border=True,key="comparison_panel"):
            render_editor_step("04","KI-Auswertung","Deine eingezeichneten Bereiche werden klassifiziert.")
            original_col,edited_col=st.columns(2)
            original_col.image(canvas_image,caption="Vorher · Original",use_container_width=True)
            edited_col.image(composite,caption="Nachher · Entwurf",use_container_width=True)
        
        try:
            labels=read_labels(None)
            model=cached_clip_model()
        except Exception as exc:
            st.error(f"Die Hugging-Face-KI kann nicht geladen werden: {exc}")
            st.stop()
        
        results=[]; failures=[]
        scale_x=original_image.width/canvas_width; scale_y=original_image.height/canvas_height
        for number,(x,y,width,height) in enumerate(boxes,start=1):
            try:
                classification_image=white_background_crop(canvas_rgba,(x,y,width,height))
                label,confidence,class_scores,raw_top=classify_crop(model,classification_image,labels)
                crop_buffer=BytesIO(); Image.fromarray(np.asarray(classification_image,dtype=np.uint8)).convert("RGB").save(crop_buffer,format="PNG")
                crop_hash=sha256(crop_buffer.getvalue()).hexdigest()
                saved_correction=get_ai_feedback_for_image(crop_hash)
                feedback_applied=bool(saved_correction and saved_correction in EXPECTED_CLASSES)
                if feedback_applied: label=saved_correction
                results.append({"number":number,"label":label,"confidence":confidence,"class_scores":class_scores,"raw_top":raw_top,"feedback_applied":feedback_applied,"image_hash":crop_hash,"position":f"x {round(x*scale_x)}, y {round(y*scale_y)} px","size":f"{round(width*scale_x)} × {round(height*scale_y)} px","box":(x,y,width,height),"classification_image":classification_image})
            except Exception as exc: failures.append(f"Bereich {number}: {exc}")
        annotated=annotate_regions(composite,results)
        counts=Counter(item["label"] for item in results)
        if slide == 4:
            with st.container(border=True,key="results_panel"):
                annotated_col,count_col=st.columns([1.5,1])
                annotated_col.image(annotated,caption="KI-erkannt",use_container_width=True)
                with count_col:
                    st.markdown("#### Anzahl je Kategorie")
                    for name,amount in sorted(counts.items()): st.metric(name,amount)
                    for item in results:
                        st.image(item["classification_image"],caption=f'{item["number"]}. {item["label"]} · {item["confidence"]:.0%}',width=140)
                        st.caption(f'{item["position"]} · {item["size"]}')
                        with st.expander("Weitere passende Stadtkategorien", expanded=False):
                            for class_name, class_score in item.get("raw_top", []):
                                st.write(str(class_name) + ": " + str(round(class_score*100,1)) + "%")
                if failures: st.warning("Einige Bereiche wurden übersprungen: "+"; ".join(failures))
            st.caption("Die KI berücksichtigt nur passende Stadt-Kategorien. Wenn keine davon ausreichend gut passt, wird das Objekt als „Nicht eindeutig erkannt“ markiert. Gespeicherte Korrekturen für identische Bildbereiche werden später übernommen.")
            with st.expander("KI-Bewertung korrigieren oder Fehler melden", expanded=False):
                feedback_items = results
                for feedback_item in feedback_items:
                    with st.container(border=True):
                        st.write(f"**Bereich {feedback_item['number']}** · KI: {feedback_item['label']} ({feedback_item['confidence']:.0%})")
                        corrected = st.selectbox("Korrekte Kategorie", EXPECTED_CLASSES, index=EXPECTED_CLASSES.index(feedback_item['label']) if feedback_item['label'] in EXPECTED_CLASSES else 0, key=f"feedback_correct_{feedback_item['number']}")
                        reason = st.text_area("Was war falsch oder unklar? (optional)", key=f"feedback_reason_{feedback_item['number']}")
                        if st.button("Feedback speichern", key=f"feedback_save_{feedback_item['number']}"):
                            try:
                                save_ai_feedback(original_label=feedback_item['label'], corrected_label=corrected, confidence=feedback_item['confidence'], reason=reason, username=st.session_state.get('account_username',''), image_hash=feedback_item.get('image_hash',''))
                                st.success("Feedback gespeichert. Danke!")
                            except Exception as exc:
                                st.error(f"Feedback konnte nicht gespeichert werden: {exc}")
            with st.expander("Evaluation – bisherige Feedbacks", expanded=False):
                if st.session_state.get("account_username"):
                    feedback_summary = get_ai_feedback_summary()
                    if feedback_summary:
                        st.caption(f"{len(feedback_summary)} gespeicherte Korrekturen")
                        for old_label, new_label, confidence, reason_text, created_at in feedback_summary[:30]:
                            st.write(f"{old_label} → {new_label} · {confidence:.0%} · {created_at}")
                            if reason_text: st.caption(reason_text)
                    else: st.caption("Noch keine Korrekturen gesammelt.")
                st.caption("Die KI klassifiziert die markierten Bereiche einzeln auf weißem Hintergrund.")
            if st.button("Weiter zur Projektbeschreibung", use_container_width=True): move_slide(5)
            st.stop()
        
        # Slide 5: description and publishing
        if slide == 5:
            with st.container(border=True,key="proposal_panel"):
                render_editor_step("05","Projektbeschreibung und Einreichung","Überprüfe den Vorschlag, gib ihm einen Titel und teile ihn.")
                if results:
                    try: suggested_title,suggested_description=describe_project(dict(counts))
                    except ValueError: suggested_title="Stadtidee"; suggested_description="Ein Vorschlag zur Verbesserung dieses Ortes."
                    detail=", ".join(f"{count} × {label}" for label,count in counts.items())
                    # Defensive fallback: read the visible widget value as well as the saved value.
                    location_name = str(st.session_state.get("wizard_location") or st.session_state.get("wizard_location_input") or "").strip()
                    project_date = st.session_state.get("wizard_date") or st.session_state.get("wizard_date_input") or datetime.now().date()
                    if location_name and not st.session_state.get("wizard_location"):
                        st.session_state["wizard_location"] = location_name
                    generated_description=f"An diesem Ort ({location_name}) am {project_date.strftime('%d.%m.%Y')} wurden folgende Ergänzungen vorgeschlagen: {detail}. {suggested_description}"
                    st.markdown("**Beschreibung**"); st.write(generated_description)
                    count_signature=sha256(json.dumps(dict(counts),ensure_ascii=False,sort_keys=True).encode("utf-8")).hexdigest()[:12]
                    with st.form(f"submit_project_{count_signature}"):
                        project_title=st.text_input("Projekttitel",value=suggested_title,key=f"new_editor_title_{count_signature}")
                        submitted=st.form_submit_button("Projekt einreichen")
                    if submitted:
                        try:
                            if not location_name: raise ValueError("Bitte gib den Ortsnamen ein.")
                            save_project(title=project_title,description=generated_description,counts=dict(counts),items=results,original=original_image,edited=composite,annotated=annotated,database=PROJECTS_DB,location=location_name,city=st.session_state.get("account_city", ""),author=st.session_state.get("account_username", ""))
                        except (OSError,ValueError) as exc: st.error(f"Projekt konnte nicht gespeichert werden: {exc}")
                        except Exception as exc: st.error(f"Datenbankfehler beim Speichern: {exc}")
                        else:
                            st.success("Dein Vorschlag wurde gespeichert! Du kannst direkt ein weiteres Projekt erstellen.")
                            # Reset wizard data and bump uploader widget keys for a fresh project.
                            st.session_state["wizard_reset_n"] = st.session_state.get("wizard_reset_n", 0) + 1
                            for state_key in ("wizard_upload_bytes", "wizard_upload_name", "wizard_canvas_rgba", "wizard_composite", "wizard_boxes", "wizard_location", "wizard_date", "wizard_drawing_initial", "wizard_drawing_latest", "wizard_drawing_restore_target", "wizard_drawing_restore_acknowledged", "wizard_drawing_removed_object"):
                                st.session_state.pop(state_key, None)
                            st.session_state["editor_slide"] = 1
                            st.rerun()
            if st.button("Zurück zur Analyse",use_container_width=True): move_slide(4)
        back_col,_=st.columns([1,2])
        if back_col.button("Zurück zum Zeichnen",use_container_width=True): move_slide(3)
        
    project_creation_dialog()

# Transparenzhinweis zur Entwicklung und KI-Nutzung
st.divider()
st.caption("Entwicklung: Diese App wurde mit Unterstützung künstlicher Intelligenz (KI) entwickelt. Die Bilderkennung nutzt OpenAI CLIP ViT-Base-Patch32 (openai/clip-vit-base-patch32) über Hugging Face.")
