import streamlit as st
import openai
import json
import os
from datetime import datetime

OPENAI_API_KEY = ""
DATA_FILE = "travel_data.json"

def load_travel_data():
    """Load travel data from JSON file if it exists"""
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('past_trips', {})
        except (json.JSONDecodeError, FileNotFoundError, KeyError) as e:
            st.warning(f"Could not load existing travel data: {str(e)}")
            return {}
    return {}

def save_travel_data(past_trips):
    """Save travel data to JSON file"""
    try:
        data = {
            'past_trips': past_trips,
            'last_updated': datetime.now().isoformat()
        }
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        st.error(f"Could not save travel data: {str(e)}")
        return False

def get_travel_recommendations(destination, num_recommendations, travel_content, past_trips, interests=""):
    client = openai.OpenAI(api_key=OPENAI_API_KEY)
    
    past_trips_text = ""
    for city, places in past_trips.items():
        if places:
            past_trips_text += f"In {city}, I liked: {', '.join(places)}\n"
    
    interests_text = f"\n\nWhat I want to see/do: {interests}" if interests.strip() else ""
    
    prompt = f"""Based on my travel preferences and the provided information, give me {num_recommendations} personalized recommendations for {destination}.

My past travel preferences:
{past_trips_text if past_trips_text else "No past travel data provided"}{interests_text}

Travel information about {destination}:
{travel_content}

Please provide exactly {num_recommendations} specific place/activity recommendations that match my preferences. Format as a numbered list with brief descriptions."""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7
    )
    
    return response.choices[0].message.content

def main():
    st.set_page_config(page_title="Travel Itinerary Planner", layout="wide")
    
    # Initialize session state with data from JSON file
    if 'past_trips' not in st.session_state:
        st.session_state.past_trips = load_travel_data()
    
    # Auto-save functionality
    if 'data_changed' not in st.session_state:
        st.session_state.data_changed = False
    
    tab1, tab2 = st.tabs(["Plan New Trip", "Past Travel"])
    
    with tab1:
        st.header("Plan New Trip")
        
        # Create columns to reduce input widths
        col1, col2, col3 = st.columns([2, 2, 3])
        
        with col1:
            destination = st.text_input("Destination City")
        with col2:
            interests = st.text_input("What do I want to see", placeholder="e.g., museums, food, nature...")
        with col3:
            num_recommendations = st.number_input("Number of recommendations", min_value=1, max_value=20, value=5)
        
        travel_content = st.text_area("TripAdvisor/Travel page content", height=200, placeholder="Paste travel website content here...")
        
        if st.button("Get recommendations!"):
            if destination and travel_content:
                with st.spinner("Getting personalized recommendations..."):
                    try:
                        recommendations = get_travel_recommendations(
                            destination, 
                            num_recommendations, 
                            travel_content, 
                            st.session_state.past_trips,
                            interests
                        )
                        st.subheader(f"Recommendations for {destination}")
                        st.write(recommendations)
                    except Exception as e:
                        st.error(f"Error getting recommendations: {str(e)}")
            else:
                st.warning("Please fill in destination and travel content")
    
    with tab2:
        st.header("Past Travel")
        
        # Display existing cities
        if st.session_state.past_trips:
            st.subheader("Your Past Travel Cities")
            
            # Create columns for better layout
            cols = st.columns(min(3, len(st.session_state.past_trips)))
            
            cities_list = list(st.session_state.past_trips.keys())
            for idx, city in enumerate(cities_list):
                col_idx = idx % 3
                with cols[col_idx]:
                    with st.expander(f"📍 {city} ({len([p for p in st.session_state.past_trips[city] if p.strip()])} places)", expanded=False):
                        places = st.session_state.past_trips[city]
                        
                        # Display places for this city
                        for i, place in enumerate(places):
                            col1, col2 = st.columns([4, 1])
                            with col1:
                                new_place = st.text_input(f"Place {i+1}", value=place, key=f"place_{city}_{i}")
                                if new_place != place:
                                    st.session_state.past_trips[city][i] = new_place
                                    st.session_state.data_changed = True
                            with col2:
                                if st.button("❌", key=f"remove_{city}_{i}", help="Remove place"):
                                    st.session_state.past_trips[city].pop(i)
                                    # Save immediately when removing place
                                    save_travel_data(st.session_state.past_trips)
                                    st.rerun()
                        
                        # Add new place button
                        if st.button("➕ Add Place", key=f"add_{city}"):
                            st.session_state.past_trips[city].append("")
                            st.rerun()
                        
                        # Remove city button
                        if st.button(f"🗑️ Delete {city}", key=f"delete_city_{city}", type="secondary"):
                            del st.session_state.past_trips[city]
                            # Save immediately when deleting city
                            if save_travel_data(st.session_state.past_trips):
                                st.success(f"Deleted {city}! ✅ Saved automatically")
                            else:
                                st.error("Deleted city but failed to save!")
                            st.rerun()
        
        st.divider()
        
        # Add new city section
        st.subheader("Add New City")
        col1, col2 = st.columns([3, 1])
        with col1:
            new_city_name = st.text_input("City Name", placeholder="Enter city name...")
        with col2:
            st.write("")
            st.write("")
            if st.button("➕ Add City", disabled=not new_city_name.strip()):
                if new_city_name.strip() and new_city_name not in st.session_state.past_trips:
                    st.session_state.past_trips[new_city_name.strip()] = []
                    # Save immediately when adding new city
                    if save_travel_data(st.session_state.past_trips):
                        st.success(f"Added {new_city_name}! ✅ Saved automatically")
                    else:
                        st.error("Added city but failed to save!")
                    st.rerun()
                elif new_city_name in st.session_state.past_trips:
                    st.warning("City already exists!")
        
        # Auto-save data when changes are made
        if st.session_state.data_changed:
            # Clean up empty places
            for city in st.session_state.past_trips:
                st.session_state.past_trips[city] = [place for place in st.session_state.past_trips[city] if place.strip()]
            
            if save_travel_data(st.session_state.past_trips):
                st.session_state.data_changed = False
                # Show a subtle success message
                st.success("✅ Data saved automatically!", icon="💾")
        
        # Show data status
        if st.session_state.past_trips:
            st.divider()
            st.caption("💾 All changes are saved automatically")

if __name__ == "__main__":
    main()
