import os

import requests
import streamlit as st

API_URL = os.environ["API_URL"]

st.set_page_config(page_title="Estimateur de prix", page_icon="🚗")
st.title("Rental Car : estimateur de prix journalier")


@st.cache_data(ttl=300)
def get_options():
    r = requests.get(f"{API_URL}/options", timeout=10)
    r.raise_for_status()
    return r.json()


try:
    opt = get_options()
except Exception as e:
    st.error(f"API injoignable : {e}")
    st.stop()

rg = opt["_ranges"]

with st.form("car"):
    c1, c2 = st.columns(2)
    brand = c1.selectbox("Marque", opt["brand"])
    car_type = c2.selectbox("Type de véhicule", opt["car_type"])
    fuel = c1.selectbox("Carburant", opt["fuel"])
    paint_color = c2.selectbox("Couleur", opt["paint_color"])

    mileage = c1.number_input(
        "Kilométrage",
        min_value=rg["mileage"]["min"], max_value=rg["mileage"]["max"],
        value=(rg["mileage"]["min"] + rg["mileage"]["max"]) / 2, step=1000.0,
    )
    engine_power = c2.number_input(
        "Puissance moteur",
        min_value=rg["engine_power"]["min"], max_value=rg["engine_power"]["max"],
        value=(rg["engine_power"]["min"] + rg["engine_power"]["max"]) / 2, step=5.0,
    )
    date_reg = st.slider(
        "Année de première immatriculation",
        int(rg["date_of_first_registration"]["min"]),
        int(rg["date_of_first_registration"]["max"]),
        2016,
    )

    st.write("Options")
    o1, o2, o3 = st.columns(3)
    has_gps = o1.selectbox("GPS", opt["has_gps"])
    has_ac = o2.selectbox("Climatisation", opt["has_air_conditioning"])
    automatic = o3.selectbox("Boîte automatique", opt["automatic"])
    speed_reg = o1.selectbox("Régulateur de vitesse", opt["has_speed_regulator"])
    winter = o2.selectbox("Pneus hiver", opt["winter_tires"])

    submitted = st.form_submit_button("Estimer le prix")

if submitted:
    payload = [{
        "brand": brand,
        "mileage": float(mileage),
        "date_of_first_registration": float(date_reg),
        "engine_power": float(engine_power),
        "fuel": fuel,
        "paint_color": paint_color,
        "car_type": car_type,
        "has_gps": has_gps,
        "has_air_conditioning": has_ac,
        "automatic": automatic,
        "has_speed_regulator": speed_reg,
        "winter_tires": winter,
    }]
    r = requests.post(f"{API_URL}/predict", json=payload, timeout=30)
    if r.ok:
        st.metric("Prix journalier estimé", f"{r.json()['predictions'][0]:.2f}")
    else:
        st.error(f"Erreur {r.status_code} : {r.text}")