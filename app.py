#### Overall setup
#########################################################

import streamlit as st
import pandas as pd
import numpy as np
import pickle
import datetime
import plotly.graph_objects as go
from urllib.parse import quote

# Defining some general properties of the app
st.set_page_config(
    page_title= "Hotel Booking Platform",
    layout="wide"
    )

red = "#ff4b4b"   # the red of the slider (Streamlit primary colour)

# Look of the page (CSS)
st.markdown("""
<style>
/* less empty space at the top, no Streamlit header bar */
.block-container {padding-top: 0.6rem; padding-bottom: 0.5rem; max-width: 100%;}
header[data-testid="stHeader"] {display: none;}

/* slim title bar across the page */
.titlebar {background: #14213d; color: white; padding: 0.45rem 1rem; border-radius: 6px;
           font-size: 1.15rem; font-weight: 600; margin-bottom: 0.5rem;}

/* red frame and red heading for the box of the selected night */
.st-key-detail_box, .st-key-tool_box {border: 2px solid #ff4b4b !important; border-radius: 8px;}
.st-key-detail_box h3, .st-key-tool_box h3 {color: #ff4b4b; padding: 0;}

/* info sign: an "i" in a circle instead of the "?" of Streamlit */
[data-testid=stTooltipIcon] svg {display: none;}
[data-testid=stTooltipIcon] button::after {content: "i"; display: inline-flex; align-items: center; justify-content: center;
  width: 15px; height: 15px; border: 1.5px solid #666; border-radius: 50%; font: italic 700 11px Georgia, serif; color: #666;}

/* info text: a small box next to the sign */
[data-testid=stTooltipContent], [data-testid=stDataFrameTooltipContent] {max-width: 300px;}

/* smaller numbers in the tiles */
[data-testid=stMetricValue] {font-size: 1.7rem;}
</style>
""", unsafe_allow_html=True)

# Define Load functions
@st.cache_resource
def load_bookings():
    bookings = pd.read_csv("bookings.csv", parse_dates=["status_date", "arrival_date", "booking_date", "cancel_date"])
    return(bookings)

@st.cache_resource
def load_nights():
    nights = pd.read_csv("nights.csv", parse_dates=["night", "arrival_date", "booking_date", "cancel_date"])
    return(nights)

@st.cache_resource
def load_model(filename):
    loaded_model = pickle.load(open(filename, "rb"))
    return(loaded_model)

@st.cache_resource
def load_inputs(bookings):
    # the inputs of Models 1 and 2 for all bookings, as in notebook 05, section 2
    X_all = pd.get_dummies(bookings[["hotel", "lead_time", "arrival_date_month", "arrival_date_week_number", "arrival_date_day_of_month",
                                     "stays_in_weekend_nights", "stays_in_week_nights", "adults", "children", "babies", "meal",
                                     "market_segment", "distribution_channel", "is_repeated_guest", "previous_cancellations",
                                     "previous_bookings_not_canceled", "reserved_room_type", "deposit_type", "days_in_waiting_list",
                                     "customer_type", "adr"]], drop_first=True)
    X_all.index = bookings["booking_id"]
    return(X_all)

# Load Data and Models
bookings = load_bookings()
nights = load_nights()
model1 = load_model("model1_new_booking.sav")   # Model 1: new booking (notebook 02)
model2 = load_model("model2_on_books.sav")      # Model 2: booking on the books (notebook 03)
model3_city = load_model("model3_city.sav")     # Model 3: usual price, City Hotel (notebook 04, section 12)
model3_resort = load_model("model3_resort.sav") # Model 3: usual price, Resort Hotel (notebook 04, section 12)

# Load Input Columns
model1_columns = pd.read_csv("model1_columns.csv")["0"]
model2_columns = pd.read_csv("model2_columns.csv")["0"]
model3_city_columns = pd.read_csv("model3_city_columns.csv")["0"]
model3_resort_columns = pd.read_csv("model3_resort_columns.csv")["0"]

# Model Inputs for all Bookings
X_all = load_inputs(bookings)

# Settings (they can be changed here only)
capacity = {"City Hotel": 226, "Resort Hotel": 187}   # assumption A1: highest occupied rooms recorded
cap = 0.9                                            # assumption A5: no booking counts as more than 90% likely to cancel
model3 = {"City Hotel": model3_city, "Resort Hotel": model3_resort}
model3_columns = {"City Hotel": model3_city_columns, "Resort Hotel": model3_resort_columns}

# suggested safety buffer in rooms, for 1 / 2 to 3 / 4 to 7 / 8 to 14 / 15 to 30 days ahead
# source: notebook 05, section 7 (data/safety_buffer.csv): 95% quantile of the forecast shortfall, January to April 2017, rounded up
buffer_values = {"City Hotel": [4, 7, 10, 14, 15], "Resort Hotel": [2, 3, 4, 6, 7]}

# colour themes for the title bar and the charts; "Classic" is the look of version 5. The red of the selection is the same in every theme.
themes = {
    "Classic": {"title": "#14213d", "occupied": "#1f77b4", "cancel": "#aec7e8",
                "city": "#2a9d8f", "city_light": "#b7e0da", "resort": "#e9a03b", "resort_light": "#f6dcae"},
    "Ocean":   {"title": "#0b3c5d", "occupied": "#0b7fab", "cancel": "#acd3e2",
                "city": "#257de0", "city_light": "#b5d3f4", "resort": "#00b894", "resort_light": "#a8e7db"},
    "Forest":  {"title": "#1b4332", "occupied": "#2d8a4e", "cancel": "#b8d7c3",
                "city": "#008a17", "city_light": "#a8d7b0", "resort": "#f2a600", "resort_light": "#fbe1a8"},
    "Plum":    {"title": "#3b1f5b", "occupied": "#6a4ce2", "cancel": "#ccc2f5",
                "city": "#6a4ce2", "city_light": "#ccc2f5", "resort": "#f2a600", "resort_light": "#fbe1a8"}}
hotel_short = {"City Hotel": "City", "Resort Hotel": "Resort"}   # short hotel names for labels


#### Functions of notebook 05 (copied unchanged)
#########################################################

def usual_price_standard_room(hotel, today, night_dates):
    # one row per night with the 10 inputs of Model 3
    room = pd.DataFrame({
        "reserved_room_type": "A",
        "arrival_date_month": night_dates.dt.month_name(),
        "arrival_weekday": night_dates.dt.day_name(),
        "nights": 3,
        "adults": 2,
        "children": 0,
        "babies": 0,
        "meal": "BB",
        "lead_time": (night_dates - today).dt.days,
        "arrival_date_year": night_dates.dt.year})

    # the same columns as in notebook 04, in the same order
    room = pd.get_dummies(room, drop_first=False)
    room = room.reindex(columns=model3_columns[hotel], fill_value=0)
    room = room.astype(float)
    room["const"] = 1

    return model3[hotel].predict(room)

def night_forecast(hotel, today):
    # 1) rooms on the books today for the next 30 nights
    first_night = today + pd.Timedelta(days=1)
    last_night = today + pd.Timedelta(days=30)
    rooms = nights.loc[(nights["hotel"] == hotel) &
                       (nights["night"] >= first_night) & (nights["night"] <= last_night) &
                       (nights["booking_date"] <= today) &
                       ((nights["is_canceled"] == 0) | (nights["cancel_date"] > today)),].copy()
    rooms["booked"] = 1
    rooms["in_house"] = (rooms["arrival_date"] <= today).astype(int) # guests already in the hotel
    rooms["actual_kept"] = 1 - rooms["is_canceled"]                  # for the check only

    # 2) bookings that have not arrived yet: inputs and probabilities
    ids = rooms.loc[rooms["arrival_date"] > today, "booking_id"].unique()
    dates = bookings.loc[bookings["booking_id"].isin(ids), ["booking_id", "arrival_date", "booking_date"]].copy()
    dates.index = dates["booking_id"]
    X_new = X_all.loc[ids,].copy()
    X_new["days_until_arrival"] = (dates["arrival_date"] - today).dt.days
    X_new["days_survived"] = (today - dates["booking_date"]).dt.days
    probability_model2 = model2.predict_proba(X_new[model2_columns])[:,1]
    probability_model1 = model1.predict_proba(X_new[model1_columns])[:,1]

    # 3) bring the probabilities to the night rows
    probabilities = pd.DataFrame({
        "booking_id": ids,
        "exp_cancellations": np.minimum(probability_model2, cap),
        "exp_cancellations_no_cap": probability_model2,
        "exp_cancellations_model1": probability_model1})
    rooms = rooms.merge(probabilities, on="booking_id", how="left")
    rooms.loc[rooms["in_house"] == 1, ["exp_cancellations", "exp_cancellations_no_cap", "exp_cancellations_model1"]] = 0

    # 4) one row per night
    forecast = rooms.groupby("night")[["booked", "in_house", "actual_kept", "exp_cancellations",
                                       "exp_cancellations_no_cap", "exp_cancellations_model1"]].sum()
    forecast = forecast.reset_index()

    # 5) the remaining columns
    forecast["days_ahead"] = (forecast["night"] - today).dt.days
    forecast["exp_occupied"] = forecast["booked"] - forecast["exp_cancellations"]
    forecast["rooms_still_to_sell"] = capacity[hotel] - forecast["exp_occupied"]
    forecast["usual_price"] = usual_price_standard_room(hotel, today, forecast["night"])
    forecast["value"] = forecast["rooms_still_to_sell"].clip(lower=0) * forecast["usual_price"]

    forecast = forecast[["night", "days_ahead", "booked", "in_house", "exp_cancellations", "exp_cancellations_no_cap",
                         "exp_cancellations_model1", "exp_occupied", "actual_kept", "rooms_still_to_sell", "usual_price", "value"]]
    return forecast


#### Function for the list of bookings (page 2)
#########################################################

def bookings_on_books(hotel, today):
    # bookings on the books today that have not arrived yet and cover one of the next 30 nights
    first_night = today + pd.Timedelta(days=1)
    last_night = today + pd.Timedelta(days=30)
    rooms = nights.loc[(nights["hotel"] == hotel) &
                       (nights["night"] >= first_night) & (nights["night"] <= last_night) &
                       (nights["booking_date"] <= today) &
                       ((nights["is_canceled"] == 0) | (nights["cancel_date"] > today)) &
                       (nights["arrival_date"] > today),]
    ids = rooms["booking_id"].unique()

    listing = bookings.loc[bookings["booking_id"].isin(ids), ["booking_id", "arrival_date", "nights", "market_segment",
                                                              "booking_date", "adr"]].copy()
    listing.index = listing["booking_id"]

    # chance to cancel: Model 2 with the cap, as in night_forecast
    X_new = X_all.loc[listing.index,].copy()
    X_new["days_until_arrival"] = (listing["arrival_date"] - today).dt.days
    X_new["days_survived"] = (today - listing["booking_date"]).dt.days
    listing["chance"] = np.minimum(model2.predict_proba(X_new[model2_columns])[:,1], cap)

    listing["revenue_at_risk"] = listing["chance"] * listing["adr"] * listing["nights"]
    listing["last_night"] = listing["arrival_date"] + pd.to_timedelta(listing["nights"] - 1, unit="D")
    return listing


#### Functions for a new booking (tab 3)
#########################################################

# the distribution channel that goes with "Booked through" (the most frequent one in the data)
segment_channel = {"Online TA": "TA/TO", "Offline TA/TO": "TA/TO", "Groups": "TA/TO", "Direct": "Direct", "Corporate": "Corporate"}

def usual_price_booking(hotel, today, arrival, stay, adults, children, room_type, meal):
    # arrival: one date per row. The 10 inputs of Model 3, as in usual_price_standard_room
    room = pd.DataFrame({
        "reserved_room_type": room_type,
        "arrival_date_month": arrival.dt.month_name(),
        "arrival_weekday": arrival.dt.day_name(),
        "nights": stay,
        "adults": adults,
        "children": children,
        "babies": 0,
        "meal": meal,
        "lead_time": (arrival - today).dt.days,
        "arrival_date_year": arrival.dt.year})

    room = pd.get_dummies(room, drop_first=False)
    room = room.reindex(columns=model3_columns[hotel], fill_value=0)
    room = room.astype(float)
    room["const"] = 1

    return model3[hotel].predict(room)

def chance_new_booking(hotel, today, arrival, stay, adults, children, room_type, meal, segment, price):
    # arrival: one date per row. Model 1's chance to cancel of a new booking made today.

    # nights of the stay on a Sunday or Monday: this is what "weekend nights" counts in the data
    weekend = pd.Series(0, index=arrival.index)
    for k in range(stay):
        weekend = weekend + (arrival + pd.Timedelta(days=k)).dt.day_name().isin(["Sunday", "Monday"]).astype(int)

    # week number as in the data: weeks start on Sunday, week 1 holds 1 January
    first_day = pd.to_datetime(arrival.dt.year.astype(str) + "-01-01")
    days_before = (first_day.dt.dayofweek + 1) % 7
    week = (arrival.dt.dayofyear - 1 + days_before) // 7 + 1

    # the 21 inputs of Model 1
    booking = pd.DataFrame({
        "hotel": hotel,
        "lead_time": (arrival - today).dt.days,
        "arrival_date_month": arrival.dt.month_name(),
        "arrival_date_week_number": week,
        "arrival_date_day_of_month": arrival.dt.day,
        "stays_in_weekend_nights": weekend,
        "stays_in_week_nights": stay - weekend,
        "adults": adults,
        "children": children,
        "babies": 0,
        "meal": meal,
        "market_segment": segment,
        "distribution_channel": segment_channel[segment],
        "is_repeated_guest": 0,
        "previous_cancellations": 0,
        "previous_bookings_not_canceled": 0,
        "reserved_room_type": room_type,
        "deposit_type": "No Deposit",
        "days_in_waiting_list": 0,
        "customer_type": "Transient",
        "adr": price})

    # the same columns as in notebook 02, in the same order
    booking = pd.get_dummies(booking, drop_first=False)
    booking = booking.reindex(columns=model1_columns, fill_value=0)

    return model1.predict_proba(booking)[:,1]


#### Title bar, then two columns: options on the left, tabs on the right
#########################################################

# the title bar is written first but filled later, when hotel, today and nights are known
titlebar = st.empty()

left, right = st.columns([1, 5], gap="medium")

options = left.container(border=True)
options.markdown("**Options**")

hotel = options.selectbox("Hotel", ["City Hotel", "Resort Hotel", "Both hotels"])

today_input = options.date_input("Today",
                                 value=datetime.date(2017, 7, 1),
                                 min_value=datetime.date(2017, 5, 1),
                                 max_value=datetime.date(2017, 8, 1),
                                 help="The day you plan from. This demo runs on data from May to August 2017.")
today = pd.Timestamp(today_input)

days = options.slider("Nights ahead", 1, 30, (1, 14))

# rooms and buffer are kept per hotel, so they are still there after a switch of the hotel
if "rooms_set" not in st.session_state:
    st.session_state["rooms_set"] = {"City Hotel": capacity["City Hotel"], "Resort Hotel": capacity["Resort Hotel"]}
    st.session_state["buffer_set"] = {"City Hotel": 0, "Resort Hotel": 0}   # rooms added to the suggested buffer
rooms_set = st.session_state["rooms_set"]
buffer_set = st.session_state["buffer_set"]

# the selected night: kept as days ahead, default 14, shown as the closest night of the range
if "selected_days" not in st.session_state:
    st.session_state["selected_days"] = 14
shown_days = min(max(st.session_state["selected_days"], days[0]), days[1])

def suggested_buffer(hotel, days_ahead):
    # suggested safety buffer of one night, by days ahead (values in buffer_values)
    if days_ahead <= 1:
        step = 0
    elif days_ahead <= 3:
        step = 1
    elif days_ahead <= 7:
        step = 2
    elif days_ahead <= 14:
        step = 3
    else:
        step = 4
    return buffer_values[hotel][step]

if hotel == "Both hotels":
    hotels = ["City Hotel", "Resort Hotel"]
    both_buffer = (max(suggested_buffer("City Hotel", shown_days) + buffer_set["City Hotel"], 0) +
                   max(suggested_buffer("Resort Hotel", shown_days) + buffer_set["Resort Hotel"], 0))
    options.number_input("Rooms in the hotel", value=rooms_set["City Hotel"] + rooms_set["Resort Hotel"], disabled=True,
                         help="Both hotels together. Select one hotel to change it.")
    options.number_input("Safety buffer (rooms)", value=both_buffer, disabled=True,
                         help="Both hotels together, for the selected night. Select one hotel to change it.")
else:
    hotels = [hotel]
    rooms_set[hotel] = options.number_input("Rooms in the hotel", min_value=1, value=rooms_set[hotel], step=1, key="rooms_" + hotel,
                                            help="Rooms you can sell per night. The preset is the highest number of rooms occupied on one night in the past data. Enter your real number.")
    # the box shows the buffer of the selected night; a change is kept as rooms added to the suggested buffer of every night
    start_buffer = max(suggested_buffer(hotel, shown_days) + buffer_set[hotel], 0)
    typed_buffer = options.number_input("Safety buffer (rooms)", min_value=0, value=start_buffer, step=1,
                                        key="buffer_" + hotel + str(shown_days),
                                        help="Rooms held back in case fewer guests cancel than expected. The preset comes from past forecast errors (January to April 2017) and was enough on at least 9 of 10 nights. It is larger for nights further ahead. Raise or lower it; your change applies to every night.")
    if typed_buffer != start_buffer:
        buffer_set[hotel] = typed_buffer - suggested_buffer(hotel, shown_days)

theme = themes[options.selectbox("Colours", list(themes.keys()))]


#### The numbers of this run
#########################################################

parts = []
for h in hotels:
    # night forecast of this hotel: only the columns that are known today
    part = night_forecast(h, today)
    part = part[["night", "days_ahead", "booked", "in_house", "exp_cancellations", "exp_occupied", "usual_price"]]

    # the chosen range of nights
    part = part.loc[(part["days_ahead"] >= days[0]) & (part["days_ahead"] <= days[1]),].copy()
    part["hotel"] = h

    # safety buffer: the suggested buffer by days ahead plus the rooms the manager added or took away
    part["buffer"] = buffer_values[h][4]
    part.loc[part["days_ahead"] <= 14, "buffer"] = buffer_values[h][3]
    part.loc[part["days_ahead"] <= 7, "buffer"] = buffer_values[h][2]
    part.loc[part["days_ahead"] <= 3, "buffer"] = buffer_values[h][1]
    part.loc[part["days_ahead"] <= 1, "buffer"] = buffer_values[h][0]
    part["buffer"] = (part["buffer"] + buffer_set[h]).clip(lower=0)

    # rooms per night, with the rooms of this hotel
    part["not_booked"] = (rooms_set[h] - part["booked"]).clip(lower=0)
    part["rooms_to_fill"] = (rooms_set[h] - part["exp_occupied"]).clip(lower=0)
    part["safe_to_sell"] = (rooms_set[h] - part["exp_occupied"] - part["buffer"]).clip(lower=0)
    part["value_to_fill"] = part["rooms_to_fill"] * part["usual_price"]

    # chance to cancel of one standard new booking made today for that night (Model 1)
    part["chance_new"] = chance_new_booking(h, today, part["night"], 3, 2, 0, "A", "BB", "Online TA", part["usual_price"])
    part["value_kept"] = part["value_to_fill"] * (1 - part["chance_new"])
    part["value_lost"] = part["value_to_fill"] * part["chance_new"]
    part["chance_percent"] = part["chance_new"] * 100
    parts.append(part)
per_hotel = pd.concat(parts).reset_index(drop=True)

# one row per night: the sums over the chosen hotels
forecast = per_hotel.groupby(["night", "days_ahead"])[["booked", "exp_cancellations", "exp_occupied", "not_booked", "rooms_to_fill",
                                                      "safe_to_sell", "value_to_fill", "value_kept", "value_lost"]].sum()
forecast = forecast.reset_index()

# the night as text, such as "Sat 8 Jul" and "Saturday 8 July"
forecast["night_text"] = (forecast["night"].dt.day_name().str[:3] + " " + forecast["night"].dt.day.astype(str) + " " +
                          forecast["night"].dt.month_name().str[:3])
forecast["night_long"] = (forecast["night"].dt.day_name() + " " + forecast["night"].dt.day.astype(str) + " " +
                          forecast["night"].dt.month_name())

# bookings that have not arrived yet, for the chosen hotels, with the columns of the table
listings = []
for h in hotels:
    part = bookings_on_books(h, today)
    part["hotel"] = h
    listings.append(part)
listing = pd.concat(listings)
listing["booking_value"] = listing["adr"] * listing["nights"]
listing["expected_loss"] = listing["chance"] * listing["booking_value"]
listing["Hotel"] = listing["hotel"].str.replace(" Hotel", "")   # "City" or "Resort": keeps the table narrow
listing["Arrival"] = listing["arrival_date"].dt.date
listing["Nights"] = listing["nights"]
listing["Booked through"] = listing["market_segment"]
listing["Booked on"] = listing["booking_date"].dt.date
listing["Price per night (€)"] = listing["adr"].round().astype(int)
listing["Booking value (€)"] = listing["booking_value"].round().astype(int)
listing["Chance to cancel (%)"] = (listing["chance"] * 100).round().astype(int)
listing["Expected loss (€)"] = listing["expected_loss"].round().astype(int)

# a prepared email to reconfirm the stay; the data hold no name and no address, so the manager adds them
hotel_url = listing["hotel"].str.replace(" ", "%20")
arrival_url = (listing["arrival_date"].dt.day_name() + "%20" + listing["arrival_date"].dt.day.astype(str) + "%20" +
               listing["arrival_date"].dt.month_name() + "%20" + listing["arrival_date"].dt.year.astype(str))
nights_url = listing["nights"].astype(str) + "%20nights"
nights_url[listing["nights"] == 1] = "1%20night"
listing["Email"] = ("mailto:?subject=" + quote("Your stay at the ") + hotel_url + quote(" from ") + arrival_url + quote(": please reconfirm") +
                    "&body=" + quote("Dear guest,\r\n\r\nWe look forward to welcoming you at the ") + hotel_url + quote(" on ") + arrival_url +
                    quote(" for ") + nights_url + quote(".\r\n\r\nCould you please reply to this email to confirm your stay? "
                    "If your plans have changed, a short note helps us to prepare.\r\n\r\nThank you and kind regards,\r\nYour ") +
                    hotel_url + quote(" team"))

table_columns = ["Hotel", "Arrival", "Nights", "Booked through", "Booked on", "Price per night (€)", "Booking value (€)",
                 "Chance to cancel (%)", "Expected loss (€)", "Email"]

def night_clicked_tab1():
    points = st.session_state["nights_chart"]["selection"]["points"]
    if len(points) > 0:
        st.session_state["selected_days"] = int(round(points[0]["x"]))   # round: with two bars per night the click gives the middle of the bar (13.8 or 14.2)

def night_clicked_tab3():
    points = st.session_state["sell_chart"]["selection"]["points"]
    if len(points) > 0:
        st.session_state["selected_days"] = int(round(points[0]["x"]))   # round: with two bars per night the click gives the middle of the bar (13.8 or 14.2)
        # in "Both hotels" the first two parts of the chart are the City bars, the next two the Resort bars
        if points[0]["curve_number"] >= 2:
            st.session_state["clicked_hotel"] = "Resort Hotel"
        else:
            st.session_state["clicked_hotel"] = "City Hotel"

selected = (forecast["days_ahead"] - st.session_state["selected_days"]).abs().idxmin()
night = forecast.loc[selected, :]

# the title bar, now that everything is known
titlebar.markdown('<div class="titlebar" style="background: %s;">Hotel Booking Platform</div>' % theme["title"], unsafe_allow_html=True)

# x axis labels; the label of the selected night is red and bold
# up to 16 nights: one line ("Sat 15 Jul"). More nights: two lines ("Sat" over "15 Jul"), so the labels are never turned
two_lines = forecast.shape[0] > 16
if two_lines:
    ticktext = list(forecast["night"].dt.day_name().str[:3] + "<br>" + forecast["night"].dt.day.astype(str) + " " +
                    forecast["night"].dt.month_name().str[:3])
    frame_bottom1, frame_bottom3, margin_bottom = -0.2, -0.3, 55
else:
    ticktext = list(forecast["night_text"])
    frame_bottom1, frame_bottom3, margin_bottom = -0.13, -0.17, 45
ticktext[selected] = "<b><span style='color:" + red + "'>" + ticktext[selected] + "</span></b>"

# Plotly must not dim the bars after a click: the red frame is our own highlight
no_dimming = dict(selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1)))

tab1, tab2, tab3 = right.tabs(["1 Capacity overview", "2 Reconfirm", "3 Sell"])


#### Tab 1: Capacity overview
#########################################################

# Takeaway box: the sums over the range
box1 = tab1.container(border=True)
col1, col2, col3, col4, col5 = box1.columns(5)
col1.metric("Rooms to sell or reconfirm", f"{forecast['rooms_to_fill'].sum():,.0f}",
            help="Rooms expected to be empty on the nights shown: free rooms plus bookings likely to cancel. The safety buffer is not deducted.")
col2.metric("Not booked", f"{forecast['not_booked'].sum():,.0f}",
            help="Rooms with no booking so far.")
col3.metric("Booked, expected to cancel", f"{forecast['exp_cancellations'].sum():,.0f}",
            help="Booked rooms likely to be cancelled before the night.")
col4.metric("Safe to sell now", f"{forecast['safe_to_sell'].sum():,.0f}",
            help="Rooms you can sell today with little risk of overbooking: rooms to sell or reconfirm minus the safety buffer. Use this number when selling.")
col5.metric("Value at the usual price (€)", f"{forecast['value_to_fill'].sum():,.0f}",
            help="What the rooms to sell or reconfirm are worth at the usual price. A value, not a revenue forecast.")

tab1.markdown("**Rooms per night**",
              help="One bar per night. Solid: expected to stay. Striped: booked, likely to cancel. Grey: not booked. On top: rooms to sell or reconfirm. Click a bar for details.")

# Create a stacked plotly barchart: one bar per night
fig = go.Figure()
fig.add_trace(go.Bar(x=forecast["days_ahead"], y=forecast["exp_occupied"], name="Expected occupied",
                     marker_color=theme["occupied"], hovertemplate="%{y:.0f} rooms<extra>Expected occupied</extra>", **no_dimming))
fig.add_trace(go.Bar(x=forecast["days_ahead"], y=forecast["exp_cancellations"], name="Booked, expected to cancel",
                     marker_color=theme["cancel"], marker_pattern_shape="/",
                     hovertemplate="%{y:.0f} rooms<extra>Booked, expected to cancel</extra>", **no_dimming))
fig.add_trace(go.Bar(x=forecast["days_ahead"], y=forecast["not_booked"], name="Not booked",
                     marker_color="#e0e0e0", text=forecast["rooms_to_fill"].round().astype(int), textposition="outside",
                     textfont=dict(color="#222222", size=13),
                     hovertemplate="%{y:.0f} rooms<extra>Not booked</extra>", **no_dimming))
# red frame around the whole selected night, label included
fig.add_shape(type="rect", xref="x", yref="paper", x0=night["days_ahead"] - 0.5, x1=night["days_ahead"] + 0.5,
              y0=frame_bottom1, y1=1.0, line=dict(color=red, width=2), fillcolor="rgba(0,0,0,0)")
fig.update_layout(barmode="stack", height=300, margin=dict(l=40, r=10, t=25, b=margin_bottom),
                  yaxis_title="Rooms", legend=dict(orientation="h", y=1.15), dragmode=False,
                  xaxis=dict(tickmode="array", tickvals=forecast["days_ahead"], ticktext=ticktext, tickangle=0,
                             tickfont=dict(size=11), fixedrange=True),
                  yaxis=dict(fixedrange=True, range=[0, (forecast["exp_occupied"] + forecast["exp_cancellations"] + forecast["not_booked"]).max() * 1.12]))

# Put plotly figure in the tab; a click on a bar selects its night
tab1.plotly_chart(fig, key="nights_chart", on_select=night_clicked_tab1, selection_mode="points",
                  config={"displayModeBar": False})

# Detail of the selected night
detail = tab1.container(border=True, key="detail_box")
if night["days_ahead"] == 1:
    detail.subheader("%s, 1 day ahead" % night["night_long"])
else:
    detail.subheader("%s, %i days ahead" % (night["night_long"], night["days_ahead"]))
col1, col2, col3, col4, col5 = detail.columns(5)
col1.metric("Booked", f"{night['booked']:,.0f}")
col2.metric("Expected occupied", f"{night['exp_occupied']:,.0f}")
col3.metric("Rooms to sell or reconfirm", f"{night['rooms_to_fill']:,.0f}")
col4.metric("Safe to sell now", f"{night['safe_to_sell']:,.0f}")
if hotel == "Both hotels":
    prices = per_hotel.loc[per_hotel["days_ahead"] == night["days_ahead"], "usual_price"]
    col5.metric("Usual price, City / Resort (€)", f"{prices.iloc[0]:,.0f} / {prices.iloc[1]:,.0f}")
else:
    col5.metric("Usual price (€)", f"{per_hotel.loc[selected, 'usual_price']:,.0f}",
                help="Typical price per night for a standard room (2 adults, breakfast), based on past bookings.")


#### Tab 2: Reconfirm
#########################################################

box2 = tab2.container(border=True)   # filled below, after the two inputs

# Introducing two columns for user inputs
row_col1, row_col2 = tab2.columns([3, 1], gap="large")
labels = list(forecast["night_text"])
if len(labels) > 1:
    first_label, last_label = row_col1.select_slider("Nights", options=labels, value=(labels[0], labels[-1]),
                                                     help="Show bookings for a range of nights. Put both ends on one night to see that night only.")
else:
    row_col1.markdown("Night: **%s**" % labels[0])
    first_label, last_label = labels[0], labels[0]

chance_options = {"All bookings": 0, "10%": 0.1, "20%": 0.2, "30%": 0.3}
chance_choice = row_col2.selectbox("Chance to cancel, at least", ["All bookings", "10%", "20%", "30%"])

# creating filtered list according to the inputs
first_chosen = forecast.loc[forecast["night_text"] == first_label, "night"].min()
last_chosen = forecast.loc[forecast["night_text"] == last_label, "night"].min()

filtered_listing = listing.loc[(listing["arrival_date"] <= last_chosen) & (listing["last_night"] >= first_chosen) &
                               (listing["chance"] >= chance_options[chance_choice]),]
filtered_listing = filtered_listing.sort_values("expected_loss", ascending=False)

# rooms we expect to lose in the chosen nights: chance to cancel times the nights of the stay inside the chosen nights
first_inside = filtered_listing["arrival_date"].clip(lower=first_chosen)
last_inside = filtered_listing["last_night"].clip(upper=last_chosen)
nights_inside = (last_inside - first_inside).dt.days + 1
rooms_expected_to_cancel = (filtered_listing["chance"] * nights_inside).sum()

# Takeaway box: the bookings shown
col1, col2, col3, col4 = box2.columns(4)
col1.metric("Bookings", f"{filtered_listing.shape[0]:,.0f}",
            help="Upcoming bookings that include at least one of the selected nights.")
col2.metric("Booked, expected to cancel", f"{rooms_expected_to_cancel:,.0f}",
            help="Rooms from these bookings likely to be cancelled on the selected nights. Same count as on the Capacity overview.")
col3.metric("Booking value (€)", f"{filtered_listing['booking_value'].sum():,.0f}",
            help="Total value of these bookings: price per night × nights.")
col4.metric("Expected loss (€)", f"{filtered_listing['expected_loss'].sum():,.0f}",
            help="Revenue likely to be lost if you do nothing: chance to cancel × booking value.")

# column names with the info sign: the text shows when the mouse is on the column name
# thousands separator in the money columns (the numbers stay numbers, so sorting still works)
shown_table = filtered_listing[table_columns].style.format("{:,}", subset=["Price per night (€)", "Booking value (€)", "Expected loss (€)"])
tab2.dataframe(shown_table, hide_index=True, height=390, column_config={
    "Arrival": st.column_config.DateColumn("Arrival", format="ddd D MMM"),
    "Booked through": st.column_config.TextColumn("Booked through ⓘ", help="Sales channel. TA = travel agent, TO = tour operator."),
    "Price per night (€)": st.column_config.NumberColumn("Price per night (€) ⓘ", help="Average price per night."),
    "Booking value (€)": st.column_config.NumberColumn("Booking value (€) ⓘ", help="Price per night × nights."),
    "Chance to cancel (%)": st.column_config.NumberColumn("Chance to cancel (%) ⓘ", help="How likely the booking is to be cancelled before arrival. An estimate: use it to rank bookings."),
    "Expected loss (€)": st.column_config.NumberColumn("Expected loss (€) ⓘ", help="Chance to cancel × booking value. Highest first."),
    "Email": st.column_config.LinkColumn("✉", display_text=":material/mail:", width=50, help="Opens a ready-made email asking the guest to reconfirm. Add the guest's address before sending.")})

# Add Download Button
tab2.download_button(label = "Download this list",
                     data = filtered_listing[table_columns[:-1]].to_csv(index=False).encode("utf-8"),
                     file_name = "bookings_to_reconfirm.csv")


#### Tab 3: Sell
#########################################################

# the best night to sell: the hotel and night with the highest expected revenue kept
best = per_hotel.loc[per_hotel["value_kept"].idxmax(), :]
best_text = best["night"].day_name()[:3] + " " + str(best["night"].day) + " " + best["night"].month_name()[:3]
best_label = "Best night to sell"
if hotel == "Both hotels":
    best_label = "Best night to sell (%s)" % hotel_short[best["hotel"]]

# Takeaway box: the best night
box3 = tab3.container(border=True)
col1, col2, col3, col4, col5 = box3.columns(5)
col1.metric(best_label, best_text,
            help="The night where filling the rooms keeps the most revenue. It does not predict demand.")
col2.metric("Rooms to sell or reconfirm", f"{best['rooms_to_fill']:,.0f}")
col3.metric("Usual price (€)", f"{best['usual_price']:,.0f}",
            help="Typical price per night for a standard room on this night.")
col4.metric("Chance to cancel (%)", f"{best['chance_new'] * 100:,.0f}",
            help="How likely a typical new booking for this night is to be cancelled (2 adults, 3 nights, booked online today).")
col5.metric("Expected revenue kept (€)", f"{best['value_kept']:,.0f}",
            help="Rooms to sell or reconfirm × usual price, less the share likely to be cancelled.")

tab3.markdown("**What the free rooms are worth, per night**",
              help="One bar per night: the rooms to sell or reconfirm at the usual price. Solid: revenue you can expect to keep if sold today. Striped: likely lost to cancellations. On top: rooms to sell or reconfirm. Click a bar to price a booking for that night.")

# colours per hotel: solid = expected kept, striped = expected lost to cancellation
kept_colour = {"City Hotel": theme["city"], "Resort Hotel": theme["resort"]}
lost_colour = {"City Hotel": theme["city_light"], "Resort Hotel": theme["resort_light"]}

# the numbers on top: size 12 for up to 30 bars; with more bars smaller, so that they still fit level
# with more than 30 bars the top of the red frame is drawn a little lower, otherwise its top line is cut off
if forecast.shape[0] * len(hotels) <= 30:
    number_look = dict(textfont=dict(color="#222222", size=12))
    top_space = 1.15
    frame_top3 = 1.0
else:
    number_look = dict(textfont=dict(color="#222222", size=9), textangle=0)
    top_space = 1.15
    frame_top3 = 0.985

# with more than 16 nights the labels have two lines and the legend lies over the top line of the frame, also with one hotel
if two_lines:
    frame_top3 = 0.985

# Create a plotly barchart: per hotel one bar per night
fig3 = go.Figure()
for h in hotels:
    part = per_hotel.loc[per_hotel["hotel"] == h,]
    kept_name = "Expected revenue kept (€)"
    lost_name = "Expected lost to cancellation (€)"
    if hotel == "Both hotels":
        kept_name = hotel_short[h] + ": expected revenue kept (€)"
        lost_name = hotel_short[h] + ": expected lost to cancellation (€)"
    hover = part[["rooms_to_fill", "usual_price", "chance_percent", "value_kept"]]
    hovertext = ("Rooms to sell or reconfirm: %{customdata[0]:.0f}<br>Usual price: € %{customdata[1]:.0f}<br>" +
                 "Chance to cancel: %{customdata[2]:.0f}%<br>Expected revenue kept: € %{customdata[3]:,.0f}")
    fig3.add_trace(go.Bar(x=part["days_ahead"], y=part["value_kept"], name=kept_name,
                          marker_color=kept_colour[h], offsetgroup=h, customdata=hover,
                          hovertemplate=hovertext + "<extra>" + h + "</extra>", **no_dimming))
    fig3.add_trace(go.Bar(x=part["days_ahead"], y=part["value_lost"], base=part["value_kept"],
                          name=lost_name,
                          marker_color=lost_colour[h], marker_pattern_shape="/", offsetgroup=h, customdata=hover,
                          text=part["rooms_to_fill"].round().astype(int), textposition="outside", **number_look,
                          hovertemplate=hovertext + "<extra>" + h + "</extra>", **no_dimming))
fig3.add_shape(type="rect", xref="x", yref="paper", x0=night["days_ahead"] - 0.5, x1=night["days_ahead"] + 0.5,
               y0=frame_bottom3, y1=frame_top3, line=dict(color=red, width=2), fillcolor="rgba(0,0,0,0)")
fig3.update_layout(barmode="group", height=230, margin=dict(l=40, r=10, t=25, b=margin_bottom),
                   yaxis_title="€", legend=dict(orientation="h", y=1.2), dragmode=False,
                   xaxis=dict(tickmode="array", tickvals=forecast["days_ahead"], ticktext=ticktext, tickangle=0,
                              tickfont=dict(size=11), fixedrange=True),
                   yaxis=dict(fixedrange=True, range=[0, per_hotel["value_to_fill"].max() * top_space]))

# Put plotly figure in the tab; a click on a bar selects its night
tab3.plotly_chart(fig3, key="sell_chart", on_select=night_clicked_tab3, selection_mode="points",
                  config={"displayModeBar": False})

# the booking tool: all its inputs start again from the standard booking when the night, the hotel or today changes
tool = tab3.container(border=True, key="tool_box")
tool_heading = tool.empty()   # filled below, when the arrival is known
start = hotel + str(today.date()) + str(night["days_ahead"])

if hotel == "Both hotels":
    f0, f1, f2, f3, f4, f5, f6, f7, f8 = tool.columns([1.0, 1.3, 0.8, 0.8, 0.8, 0.9, 1.3, 1.5, 1.2])
    # the box starts on the hotel of the bar that was clicked (City Hotel before the first click)
    if "clicked_hotel" not in st.session_state:
        st.session_state["clicked_hotel"] = "City Hotel"
    tool_hotel = f0.selectbox("Hotel", hotels, index=hotels.index(st.session_state["clicked_hotel"]), format_func=hotel_short.get,
                              key="tool_hotel" + start + st.session_state["clicked_hotel"])
else:
    f1, f2, f3, f4, f5, f6, f7, f8 = tool.columns([1.3, 0.8, 0.8, 0.8, 0.9, 1.3, 1.5, 1.2])
    tool_hotel = hotel

room_types = {"City Hotel": ["A", "B", "D", "E", "F", "G"], "Resort Hotel": ["A", "C", "D", "E", "F", "G", "H"]}
meals = {"City Hotel": ["BB", "HB", "SC"], "Resort Hotel": ["BB", "HB", "FB"]}
meal_text = {"BB": "Breakfast", "HB": "Half board", "FB": "Full board", "SC": "No meal"}

arrival = f1.date_input("Arrival", value=night["night"].date(), min_value=(today + pd.Timedelta(days=1)).date(),
                        max_value=datetime.date(2017, 8, 31), key="arrival" + start)
tool_heading.subheader("New booking for %s %i %s" % (pd.Timestamp(arrival).day_name(), arrival.day, pd.Timestamp(arrival).month_name()))
stay = f2.number_input("Nights", min_value=1, max_value=14, value=3, step=1, key="stay" + start)
adults = f3.number_input("Adults", min_value=1, max_value=4, value=2, step=1, key="adults" + start)
children = f4.number_input("Children", min_value=0, max_value=3, value=0, step=1, key="children" + start)
room_type = f5.selectbox("Room type", room_types[tool_hotel], key="room" + start + tool_hotel,
                         help="Room category. A is the most common.")
meal = f6.selectbox("Meal", meals[tool_hotel], format_func=meal_text.get, key="meal" + start + tool_hotel)
segment = f7.selectbox("Booked through", ["Online TA", "Offline TA/TO", "Direct", "Corporate", "Groups"], key="segment" + start,
                       help="Sales channel. TA = travel agent, TO = tour operator.")

# usual price of this booking (Model 3). The offered price starts at the usual price
# and starts again from it when one of the inputs that change the usual price changes.
arrival_date = pd.Series([pd.Timestamp(arrival)])
usual = usual_price_booking(tool_hotel, today, arrival_date, stay, adults, children, room_type, meal).iloc[0]
offered = f8.number_input("Offered price (€)", min_value=1, value=int(round(usual)), step=1,
                          key="offered" + start + tool_hotel + str(arrival) + str(stay) + str(adults) + str(children) + room_type + meal,
                          help="Your price per night. Starts at the usual price for this booking.")

# chance to cancel of this booking at the offered price (Model 1)
chance = chance_new_booking(tool_hotel, today, arrival_date, stay, adults, children, room_type, meal, segment, offered)[0]

col1, col2, col3, col4 = tool.columns(4)
col1.metric("Chance to cancel (%)", f"{chance * 100:,.0f}",
            help="How likely this booking is to be cancelled before arrival. Assumes a new guest and no deposit.")
col2.metric("Usual price (€)", f"{usual:,.0f}",
            help="Typical price per night for a booking like this.")
# difference of the two prices as shown (whole euros), with a sign; 0 without a sign
difference = offered - int(round(usual))
if difference == 0:
    difference_text = "0"
else:
    difference_text = f"{difference:+,}"
col3.metric("Offered minus usual price (€)", difference_text)
col4.metric("Revenue we expect to keep (€)", f"{offered * stay * (1 - chance):,.0f}",
            help="Offered price × nights, less the chance of cancellation.")
