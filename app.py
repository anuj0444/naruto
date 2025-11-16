from flask import Flask, render_template, request, redirect, url_for, jsonify
import json
import time
from datetime import datetime, timedelta
from urllib.parse import quote_plus
import math
import random

app = Flask(__name__)

# Simple database to store trips (for demo only)
trips = {}
current_id = 0

# Real-time data storage
trip_chats = {}  # {trip_id: [messages]}
trip_activities = {}  # {trip_id: [activities]}
trip_reactions = {}  # {trip_id: {destination: [reactions]}}
trip_itineraries = {}  # {trip_id: itinerary_data}
trip_transport_plans = {}  # {trip_id: transport_data}

# Sample destinations
DESTINATIONS = [
    'Paris, France', 'Tokyo, Japan', 'New York, USA', 
    'Bali, Indonesia', 'Rome, Italy', 'Bangkok, Thailand',
    'Barcelona, Spain', 'Lisbon, Portugal', 'Switzerland',
    'Amsterdam, Netherlands', 'Greek Islands', 'Queenstown, New Zealand',
    'Dubai, UAE', 'London, UK', 'California, USA', 'Kyoto, Japan',
    'Washington DC, USA', 'Munich, Germany', 'Costa Rica', 'Istanbul, Turkey'
]

# Destination images
DESTINATION_IMAGES = {
    'Paris, France': 'https://images.unsplash.com/photo-1502602898536-47ad22581b52?w=600',
    'Tokyo, Japan': 'https://images.unsplash.com/photo-1540959733332-45e5c2f79d2a?w=600',
    'New York, USA': 'https://images.unsplash.com/photo-1496442226666-8d4d0e62e6e9?w=600',
    'Bali, Indonesia': 'https://images.unsplash.com/photo-1518548419970-58e3b4079ab2?w=600',
    'Rome, Italy': 'https://images.unsplash.com/photo-1552832230-c0197dd311b5?w=600',
    'Bangkok, Thailand': 'https://images.unsplash.com/photo-1552733407-5d5c46c3bb3b?w=600',
    'Barcelona, Spain': 'https://images.unsplash.com/photo-1583422409516-2895a77efded?w=600',
    'Lisbon, Portugal': 'https://images.unsplash.com/photo-1585208798174-6cedd86e019a?w=600',
    'Switzerland': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=600',
    'Amsterdam, Netherlands': 'https://images.unsplash.com/photo-1484352491158-830c7f342dff?w=600',
    'Greek Islands': 'https://images.unsplash.com/photo-1536152470836-b943b246224c?w=600',
    'Queenstown, New Zealand': 'https://images.unsplash.com/photo-1507699622108-4be3abd695ad?w=600'
}

# Transportation Modes Configuration
TRANSPORTATION_MODES = {
    'walking': {
        'name': '🚶 Walking',
        'cost_per_km': 0,
        'speed_kmh': 5,
        'max_distance_km': 3,
        'eco_score': 10,
        'co2_per_km': 0,
        'description': 'Free and healthy for short distances',
        'icon': '🚶'
    },
    'public_transit': {
        'name': '🚍 Public Transit',
        'cost_per_km': 0.3,
        'speed_kmh': 15,
        'eco_score': 8,
        'co2_per_km': 0.05,
        'description': 'Affordable and efficient in cities',
        'icon': '🚍'
    },
    'rideshare': {
        'name': '🚖 Rideshare',
        'cost_per_km': 1.5,
        'speed_kmh': 20,
        'eco_score': 4,
        'co2_per_km': 0.2,
        'description': 'Convenient door-to-door service',
        'icon': '🚖'
    },
    'rental_car': {
        'name': '🚗 Rental Car',
        'cost_per_km': 0.8,
        'speed_kmh': 25,
        'eco_score': 3,
        'co2_per_km': 0.15,
        'description': 'Maximum flexibility for groups',
        'icon': '🚗'
    },
    'biking': {
        'name': '🚲 Biking',
        'cost_per_km': 0.1,
        'speed_kmh': 12,
        'max_distance_km': 8,
        'eco_score': 10,
        'co2_per_km': 0,
        'description': 'Fast and eco-friendly for medium distances',
        'icon': '🚲'
    }
}

# City-specific transportation data
CITY_TRANSPORT_DATA = {
    'Paris, France': {
        'avg_dist_km': 2.5,
        'traffic_factor': 1.2,
        'public_transit_quality': 9,
        'walkability': 8,
        'bike_friendly': 7,
        'transport_mix': ['walking', 'public_transit', 'biking', 'rideshare']
    },
    'Tokyo, Japan': {
        'avg_dist_km': 3.0,
        'traffic_factor': 1.5,
        'public_transit_quality': 10,
        'walkability': 7,
        'bike_friendly': 6,
        'transport_mix': ['public_transit', 'walking', 'rideshare']
    },
    'New York, USA': {
        'avg_dist_km': 2.8,
        'traffic_factor': 1.4,
        'public_transit_quality': 8,
        'walkability': 8,
        'bike_friendly': 6,
        'transport_mix': ['public_transit', 'walking', 'rideshare', 'biking']
    },
    'Bali, Indonesia': {
        'avg_dist_km': 5.0,
        'traffic_factor': 1.1,
        'public_transit_quality': 4,
        'walkability': 5,
        'bike_friendly': 8,
        'transport_mix': ['biking', 'rideshare', 'walking']
    },
    'Rome, Italy': {
        'avg_dist_km': 2.2,
        'traffic_factor': 1.3,
        'public_transit_quality': 7,
        'walkability': 9,
        'bike_friendly': 5,
        'transport_mix': ['walking', 'public_transit', 'biking']
    }
}

def filter_by_budget(destinations, budget_level):
    """Filter destinations based on budget (low, medium, high)"""
    budget_map = {
        'low': ['Bangkok, Thailand', 'Bali, Indonesia', 'Lisbon, Portugal'],
        'medium': ['Tokyo, Japan', 'Barcelona, Spain', 'Rome, Italy'],
        'high': ['Paris, France', 'New York, USA', 'Switzerland']
    }
    return budget_map.get(budget_level, destinations)

def filter_by_season(destinations, season):
    """Filter destinations based on best travel season"""
    season_map = {
        'spring': ['Paris, France', 'Kyoto, Japan', 'Amsterdam, Netherlands', 'Washington DC, USA'],
        'summer': ['Bali, Indonesia', 'Barcelona, Spain', 'Greek Islands', 'California, USA'],
        'fall': ['New York, USA', 'Rome, Italy', 'Munich, Germany', 'Tokyo, Japan'],
        'winter': ['Switzerland', 'Queenstown, New Zealand', 'Dubai, UAE', 'Thailand']
    }
    return season_map.get(season, destinations)

def filter_by_trip_type(destinations, trip_type):
    """Filter destinations based on trip type preferences"""
    type_map = {
        'adventure': ['Queenstown, New Zealand', 'Switzerland', 'Colorado, USA', 'Costa Rica'],
        'beach': ['Bali, Indonesia', 'Greek Islands', 'Maldives', 'Thailand'],
        'culture': ['Rome, Italy', 'Kyoto, Japan', 'Paris, France', 'Istanbul, Turkey'],
        'city': ['New York, USA', 'Tokyo, Japan', 'Barcelona, Spain', 'London, UK'],
        'food': ['Tokyo, Japan', 'Bangkok, Thailand', 'Rome, Italy', 'Barcelona, Spain']
    }
    return type_map.get(trip_type, destinations)

# AI Personality Matching System
def ai_personality_match(members_interests, destinations):
    """AI that matches destinations to group personality"""
    destination_profiles = {
        'Paris, France': {'romance': 9, 'culture': 8, 'food': 9, 'adventure': 4, 'shopping': 7},
        'Tokyo, Japan': {'culture': 9, 'food': 10, 'adventure': 7, 'shopping': 8, 'technology': 9},
        'Bali, Indonesia': {'adventure': 8, 'relaxation': 9, 'nature': 9, 'romance': 7, 'spiritual': 8},
        'New York, USA': {'shopping': 9, 'culture': 8, 'food': 8, 'nightlife': 9, 'arts': 8},
        'Queenstown, New Zealand': {'adventure': 10, 'nature': 9, 'sports': 8, 'relaxation': 6},
        'Barcelona, Spain': {'culture': 8, 'food': 9, 'beach': 7, 'architecture': 9, 'nightlife': 8},
        'Rome, Italy': {'history': 10, 'food': 9, 'culture': 9, 'romance': 8, 'religion': 8},
        'Bangkok, Thailand': {'food': 9, 'culture': 8, 'shopping': 7, 'nightlife': 8, 'spiritual': 7},
        'Switzerland': {'nature': 10, 'adventure': 8, 'relaxation': 7, 'luxury': 8, 'sports': 7},
        'Lisbon, Portugal': {'culture': 7, 'food': 8, 'history': 7, 'relaxation': 8, 'affordable': 9},
        'Amsterdam, Netherlands': {'culture': 8, 'arts': 9, 'biking': 8, 'canals': 9, 'history': 7},
        'Greek Islands': {'beach': 10, 'relaxation': 9, 'romance': 8, 'history': 7, 'food': 8}
    }
    
    # Calculate group personality
    group_profile = {}
    for interest in members_interests:
        for key, value in interest.items():
            group_profile[key] = group_profile.get(key, 0) + value
    
    # Normalize scores
    total_members = len(members_interests)
    for key in group_profile:
        group_profile[key] = group_profile[key] / total_members
    
    # Find best matches
    matches = []
    for dest, profile in destination_profiles.items():
        if dest in destinations:
            # Calculate compatibility score
            score = 0
            for interest, group_value in group_profile.items():
                dest_value = profile.get(interest, 0)
                score += min(group_value, dest_value)
            
            # Bonus for exact matches on top interests
            top_interests = sorted(group_profile.items(), key=lambda x: x[1], reverse=True)[:2]
            for interest, value in top_interests:
                if interest in profile and profile[interest] >= 8:
                    score += 2
            
            matches.append((dest, min(score, 10)))
    
    return sorted(matches, key=lambda x: x[1], reverse=True)[:6]

# Advanced Analytics & Predictions
def predict_group_satisfaction(votes_data, winner):
    """Predict how satisfied the group will be with the result"""
    if not votes_data or winner == "No valid votes":
        return {"satisfaction_score": 0, "confidence": 0, "prediction": "Not enough data"}
    
    total_voters = len(votes_data)
    
    # Calculate satisfaction based on points for winner
    winner_points = 0
    for voter_rankings in votes_data.values():
        for i, dest in enumerate(voter_rankings):
            if dest == winner:
                winner_points += (3 - i)
    
    max_possible = total_voters * 3
    satisfaction = (winner_points / max_possible) * 100
    
    # Calculate confidence based on vote distribution
    if total_voters > 1:
        individual_scores = []
        for voter_rankings in votes_data.values():
            voter_score = 0
            for i, dest in enumerate(voter_rankings):
                if dest == winner:
                    voter_score = (3 - i) * 10
            individual_scores.append(voter_score)
        
        avg_score = sum(individual_scores) / len(individual_scores)
        variance = sum((score - avg_score) ** 2 for score in individual_scores) / len(individual_scores)
        confidence = max(0, 100 - (variance / 3))
    else:
        confidence = 50
    
    # Generate prediction
    if satisfaction >= 80:
        prediction = "🎉 Excellent match! Everyone will love this destination!"
    elif satisfaction >= 60:
        prediction = "👍 Great choice! Most people will be very happy"
    elif satisfaction >= 40:
        prediction = "🤔 Good compromise. Mixed feelings but workable"
    else:
        prediction = "⚠️ Controversial choice. Some may be disappointed"
    
    return {
        "satisfaction_score": round(satisfaction, 1),
        "confidence": round(confidence, 1),
        "prediction": prediction
    }

# Achievement System
TRIP_ACHIEVEMENTS = {
    'unanimous': {'name': '🎯 Unanimous Decision', 'desc': 'Everyone voted for the same 1st choice', 'icon': '🎯'},
    'quick_decide': {'name': '⚡ Quick Decision', 'desc': 'All votes submitted quickly', 'icon': '⚡'},
    'world_traveler': {'name': '🌍 World Traveler', 'desc': 'Voted for diverse destinations', 'icon': '🌍'},
    'budget_master': {'name': '💰 Budget Master', 'desc': 'Successfully planned a budget trip', 'icon': '💰'},
    'adventure_seeker': {'name': '🏔️ Adventure Seeker', 'desc': 'Chose an adventure destination', 'icon': '🏔️'},
    'foodie_group': {'name': '🍜 Foodie Crew', 'desc': 'Group prioritized culinary experiences', 'icon': '🍜'},
    'culture_lovers': {'name': '🏛️ Culture Lovers', 'desc': 'Focused on historical/cultural spots', 'icon': '🏛️'}
}

def check_achievements(trip, votes_data, winner):
    """Check which achievements the group earned"""
    achievements = []
    
    # Check for unanimous decision
    if votes_data:
        first_choices = [vote[0] for vote in votes_data.values()]
        if len(set(first_choices)) == 1:
            achievements.append('unanimous')
    
    # Check for budget master
    if trip.get('budget_level') == 'low':
        achievements.append('budget_master')
    
    # Check for adventure seeker
    if trip.get('trip_type') == 'adventure':
        achievements.append('adventure_seeker')
    
    # Check for foodie group
    if trip.get('trip_type') == 'food':
        achievements.append('foodie_group')
    
    # Check for culture lovers
    if trip.get('trip_type') == 'culture':
        achievements.append('culture_lovers')
    
    # Check for world traveler (diverse destinations in votes)
    if votes_data:
        all_destinations = set()
        for vote in votes_data.values():
            all_destinations.update(vote)
        if len(all_destinations) >= 5:
            achievements.append('world_traveler')
    
    return achievements

def analyze_voting_patterns(votes_data):
    """Provide insights about the voting patterns"""
    if not votes_data:
        return {}
    
    # Calculate consensus level
    total_possible_points = len(votes_data) * 6
    actual_total_points = sum(sum(3-i for i in range(3)) for _ in votes_data.values())
    
    # Find most controversial destination
    dest_rankings = {}
    for voter_rankings in votes_data.values():
        for rank, dest in enumerate(voter_rankings):
            if dest not in dest_rankings:
                dest_rankings[dest] = []
            dest_rankings[dest].append(rank + 1)
    
    controversial = []
    for dest, rankings in dest_rankings.items():
        if len(rankings) > 1:
            avg_rank = sum(rankings) / len(rankings)
            variance = sum((r - avg_rank) ** 2 for r in rankings) / len(rankings)
            controversial.append((dest, variance))
    
    controversial.sort(key=lambda x: x[1], reverse=True)
    
    return {
        'consensus_percentage': (actual_total_points / total_possible_points) * 100,
        'most_controversial': controversial[0] if controversial else None,
        'total_voters': len(votes_data)
    }

def calculate_winner(votes_data, available_destinations):
    points = {dest: 0 for dest in available_destinations}
    
    for voter_rankings in votes_data.values():
        if voter_rankings[0] in points:
            points[voter_rankings[0]] += 3
        if voter_rankings[1] in points:
            points[voter_rankings[1]] += 2
        if voter_rankings[2] in points:
            points[voter_rankings[2]] += 1
    
    if points:
        winner = max(points, key=points.get)
        return winner, points
    else:
        return "No valid votes", {}

# ENHANCED TRAVEL MODE OPTIMIZATION FUNCTIONS
def estimate_travel_time(activity1, activity2, transport_mode, destination):
    """Estimate travel time between activities"""
    city_data = CITY_TRANSPORT_DATA.get(destination, CITY_TRANSPORT_DATA['Paris, France'])
    distance = city_data['avg_dist_km']
    speed = TRANSPORTATION_MODES[transport_mode]['speed_kmh']
    
    time_variation = random.uniform(0.8, 1.2)
    travel_time = (distance / speed) * 60 * city_data['traffic_factor'] * time_variation
    return max(5, round(travel_time))

def calculate_transport_cost(distance_km, transport_mode, group_size):
    """Calculate cost for transportation"""
    base_cost = distance_km * TRANSPORTATION_MODES[transport_mode]['cost_per_km']
    
    if transport_mode in ['rideshare', 'rental_car']:
        base_cost = base_cost / min(group_size, 4)
    
    cost_variation = random.uniform(0.9, 1.1)
    return round(base_cost * cost_variation, 2)

def get_available_modes(activity1, activity2, group_size, destination):
    """Get available transportation modes based on constraints"""
    city_data = CITY_TRANSPORT_DATA.get(destination, CITY_TRANSPORT_DATA['Paris, France'])
    distance = city_data['avg_dist_km']
    
    available_modes = []
    
    for mode, mode_data in TRANSPORTATION_MODES.items():
        if 'max_distance_km' in mode_data and distance > mode_data['max_distance_km']:
            continue
        if mode == 'biking' and city_data['bike_friendly'] < 5:
            continue
        if mode == 'walking' and distance > 3:
            continue
            
        available_modes.append(mode)
    
    return available_modes

def calculate_mode_score(mode, preferences, group_size, budget_level, destination):
    """Score transportation mode based on multiple factors"""
    mode_data = TRANSPORTATION_MODES[mode]
    city_data = CITY_TRANSPORT_DATA.get(destination, CITY_TRANSPORT_DATA['Paris, France'])
    score = 0
    
    # Cost factor
    cost_weight = 0.3 if preferences['priority'] == 'cost' else 0.2
    max_cost = 2.0
    cost_score = max(0, (max_cost - mode_data['cost_per_km']) / max_cost)
    score += cost_score * cost_weight
    
    # Time factor
    time_weight = 0.4 if preferences['priority'] == 'time' else 0.3
    max_speed = 25
    time_score = mode_data['speed_kmh'] / max_speed
    score += time_score * time_weight
    
    # Eco factor
    eco_weight = 0.4 if preferences['priority'] == 'eco' else 0.2
    eco_score = mode_data['eco_score'] / 10
    score += eco_score * eco_weight
    
    # Group size optimization
    if group_size > 2 and mode in ['rental_car', 'rideshare']:
        score += 0.2
    elif group_size == 1 and mode in ['walking', 'biking']:
        score += 0.1
    
    # Budget alignment
    if budget_level == 'low' and mode in ['walking', 'public_transit']:
        score += 0.3
    elif budget_level == 'high' and mode in ['rideshare', 'rental_car']:
        score += 0.2
    
    # City-specific bonuses
    if mode == 'public_transit' and city_data['public_transit_quality'] >= 8:
        score += 0.2
    if mode == 'walking' and city_data['walkability'] >= 8:
        score += 0.2
    if mode == 'biking' and city_data['bike_friendly'] >= 7:
        score += 0.2
    
    return score

def select_mode_with_variety(scored_modes, segment_index, preferences, city_data, group_size):
    """Select transport mode with variety instead of always picking the best one"""
    if not scored_modes:
        return 'public_transit'
    
    top_modes = [mode for mode, score in scored_modes[:3]]
    
    preference_weights = {
        'cost': [0.5, 0.3, 0.2],
        'time': [0.6, 0.3, 0.1],
        'eco': [0.5, 0.3, 0.2],
        'balanced': [0.4, 0.35, 0.25]
    }
    
    weights = preference_weights.get(preferences['priority'], [0.4, 0.35, 0.25])
    
    city_mix = city_data.get('transport_mix', ['public_transit', 'walking', 'rideshare'])
    for i, mode in enumerate(top_modes):
        if mode in city_mix:
            weights[i] *= 1.2
    
    total_weight = sum(weights[:len(top_modes)])
    normalized_weights = [w/total_weight for w in weights[:len(top_modes)]]
    
    selected_index = random.choices(range(len(top_modes)), weights=normalized_weights)[0]
    return top_modes[selected_index]

def generate_transport_recommendation(plan, group_size, preferences, mode_distribution):
    """Generate AI recommendation for transportation"""
    if not plan:
        return "No transportation needed for single-activity days."
    
    if mode_distribution:
        primary_mode = max(mode_distribution.items(), key=lambda x: x[1])[0]
    else:
        primary_mode = 'walking'
    
    recommendations = {
        'cost': f"💰 Cost-optimized: Mostly {TRANSPORTATION_MODES[primary_mode]['name']} to maximize savings",
        'time': f"⏱️ Time-optimized: Balanced mix for efficient travel",
        'eco': f"🌱 Eco-friendly: Low-carbon options with walking and public transit",
        'balanced': f"⚖️ Balanced approach: Optimal mix considering cost, time, and environmental impact"
    }
    
    base_rec = recommendations.get(preferences['priority'], recommendations['balanced'])
    
    if group_size > 3:
        base_rec += " - Great for groups with cost-sharing on rides!"
    
    unique_modes = len(mode_distribution) if mode_distribution else 0
    if unique_modes >= 3:
        base_rec += " Good variety of transport modes for different needs."
    
    return base_rec

def optimize_transport_plan(activities, group_size, budget_level, destination, preferences=None):
    """AI that selects optimal transportation modes between activities with variety"""
    if preferences is None:
        preferences = {'priority': 'balanced'}
    
    if len(activities) < 2:
        return {
            'plan': [], 
            'summary': {
                'total_cost': 0, 
                'total_time_minutes': 0, 
                'total_co2_kg': 0, 
                'co2_saved_kg': 0,
                'mode_distribution': {},
                'recommendation': 'Not enough activities for transport planning'
            }
        }
    
    optimized_plan = []
    total_cost = 0
    total_time = 0
    total_co2 = 0
    
    city_data = CITY_TRANSPORT_DATA.get(destination, CITY_TRANSPORT_DATA['Paris, France'])
    
    for i in range(len(activities) - 1):
        current_activity = activities[i]
        next_activity = activities[i + 1]
        
        possible_modes = get_available_modes(current_activity, next_activity, group_size, destination)
        
        if not possible_modes:
            possible_modes = ['public_transit']
        
        scored_modes = []
        for mode in possible_modes:
            score = calculate_mode_score(mode, preferences, group_size, budget_level, destination)
            scored_modes.append((mode, score))
        
        scored_modes.sort(key=lambda x: x[1], reverse=True)
        
        best_mode = select_mode_with_variety(scored_modes, i, preferences, city_data, group_size)
        
        travel_time = estimate_travel_time(current_activity, next_activity, best_mode, destination)
        distance = city_data['avg_dist_km']
        cost = calculate_transport_cost(distance, best_mode, group_size)
        co2 = distance * TRANSPORTATION_MODES[best_mode]['co2_per_km']
        
        optimized_plan.append({
            'from': current_activity['activity'],
            'to': next_activity['activity'],
            'mode': best_mode,
            'mode_name': TRANSPORTATION_MODES[best_mode]['name'],
            'time_minutes': travel_time,
            'cost': cost,
            'co2_kg': round(co2, 2),
            'details': TRANSPORTATION_MODES[best_mode]['description'],
            'icon': TRANSPORTATION_MODES[best_mode]['icon']
        })
        
        total_cost += cost
        total_time += travel_time
        total_co2 += co2
    
    car_co2 = sum(city_data['avg_dist_km'] * 0.2 for _ in range(len(activities)-1))
    co2_saved = max(0, car_co2 - total_co2)
    
    mode_distribution = {}
    for segment in optimized_plan:
        mode_distribution[segment['mode']] = mode_distribution.get(segment['mode'], 0) + 1
    
    return {
        'plan': optimized_plan,
        'summary': {
            'total_cost': round(total_cost, 2),
            'total_time_minutes': total_time,
            'total_co2_kg': round(total_co2, 2),
            'co2_saved_kg': round(co2_saved, 2),
            'mode_distribution': mode_distribution,
            'recommendation': generate_transport_recommendation(optimized_plan, group_size, preferences, mode_distribution)
        }
    }

def optimize_complete_itinerary(itinerary, group_size, budget_level, destination, preferences=None):
    """Optimize transportation for entire itinerary"""
    if preferences is None:
        preferences = {'priority': 'balanced'}
    
    daily_plans = {}
    grand_total_cost = 0
    grand_total_time = 0
    grand_total_co2 = 0
    
    for day in range(1, 6):
        day_activities = [a for a in itinerary.get('activities', []) if a['day'] == day]
        if len(day_activities) > 1:
            try:
                day_plan = optimize_transport_plan(day_activities, group_size, budget_level, destination, preferences)
                daily_plans[day] = day_plan
                grand_total_cost += day_plan['summary']['total_cost']
                grand_total_time += day_plan['summary']['total_time_minutes']
                grand_total_co2 += day_plan['summary']['total_co2_kg']
            except Exception as e:
                print(f"Error optimizing day {day}: {e}")
                daily_plans[day] = {
                    'plan': [], 
                    'summary': {
                        'total_cost': 0, 
                        'total_time_minutes': 0, 
                        'total_co2_kg': 0, 
                        'co2_saved_kg': 0,
                        'mode_distribution': {},
                        'recommendation': f'Error: {str(e)}'
                    }
                }
        else:
            daily_plans[day] = {
                'plan': [], 
                'summary': {
                    'total_cost': 0, 
                    'total_time_minutes': 0, 
                    'total_co2_kg': 0, 
                    'co2_saved_kg': 0,
                    'mode_distribution': {},
                    'recommendation': 'Not enough activities for transport planning'
                }
            }
    
    overall_mode_distribution = {}
    for day_plan in daily_plans.values():
        for mode, count in day_plan.get('summary', {}).get('mode_distribution', {}).items():
            overall_mode_distribution[mode] = overall_mode_distribution.get(mode, 0) + count
    
    return {
        'daily_plans': daily_plans,
        'trip_summary': {
            'total_cost': round(grand_total_cost, 2),
            'total_time_minutes': grand_total_time,
            'total_co2_kg': round(grand_total_co2, 2),
            'avg_daily_cost': round(grand_total_cost / max(len([p for p in daily_plans.values() if p['plan']]), 1), 2),
            'mode_distribution': overall_mode_distribution,
            'preferences': preferences
        }
    }

# AI Itinerary Generator System
def generate_itinerary(destination, trip_duration=5, budget_level='medium', trip_type='culture'):
    """AI that generates complete travel itineraries"""
    
    itinerary_templates = {
        'Paris, France': {
            'description': 'The City of Light - Romantic streets, world-class art, and exquisite cuisine',
            'activities': [
                {'day': 1, 'time': 'Morning', 'activity': 'Eiffel Tower visit & photos', 'duration': '3 hours', 'cost': 'Medium'},
                {'day': 1, 'time': 'Afternoon', 'activity': 'Louvre Museum exploration', 'duration': '4 hours', 'cost': 'Medium'},
                {'day': 1, 'time': 'Evening', 'activity': 'Seine River cruise', 'duration': '2 hours', 'cost': 'High'},
                {'day': 2, 'time': 'Morning', 'activity': 'Notre-Dame Cathedral & Île de la Cité', 'duration': '3 hours', 'cost': 'Free'},
                {'day': 2, 'time': 'Afternoon', 'activity': 'Montmartre & Sacré-Cœur', 'duration': '4 hours', 'cost': 'Low'},
                {'day': 2, 'time': 'Evening', 'activity': 'Traditional French dinner in Le Marais', 'duration': '3 hours', 'cost': 'High'},
                {'day': 3, 'time': 'Morning', 'activity': 'Versailles Palace day trip', 'duration': '6 hours', 'cost': 'High'},
                {'day': 3, 'time': 'Evening', 'activity': 'Champs-Élysées shopping & Arc de Triomphe', 'duration': '3 hours', 'cost': 'Medium'},
                {'day': 4, 'time': 'Morning', 'activity': 'Musée d\'Orsay impressionist art', 'duration': '3 hours', 'cost': 'Medium'},
                {'day': 4, 'time': 'Afternoon', 'activity': 'Luxembourg Gardens relaxation', 'duration': '2 hours', 'cost': 'Free'},
                {'day': 5, 'time': 'Morning', 'activity': 'Local market visit & souvenir shopping', 'duration': '3 hours', 'cost': 'Low'},
                {'day': 5, 'time': 'Afternoon', 'activity': 'Last-minute exploration & departure', 'duration': '4 hours', 'cost': 'Low'}
            ],
            'budget_tips': {
                'low': 'Use metro passes, free museum days, picnic lunches',
                'medium': 'Mix of fine dining and casual eateries, museum passes',
                'high': 'Fine dining, private tours, luxury experiences'
            },
            'must_try_foods': ['Croissants', 'Macarons', 'Wine & Cheese', 'Crêpes', 'Steak Frites'],
            'ai_insights': {
                'best_season': 'Spring (April-June) or Fall (September-October)',
                'ideal_duration': '5-7 days',
                'travel_style': f"Perfect for {trip_type} enthusiasts",
                'pro_tip': 'Book attractions in advance for Paris'
            }
        },
        'Tokyo, Japan': {
            'description': 'Ultra-modern meets traditional - cutting-edge technology and ancient temples',
            'activities': [
                {'day': 1, 'time': 'Morning', 'activity': 'Senso-ji Temple & Asakusa district', 'duration': '3 hours', 'cost': 'Free'},
                {'day': 1, 'time': 'Afternoon', 'activity': 'Tokyo Skytree observation deck', 'duration': '3 hours', 'cost': 'Medium'},
                {'day': 1, 'time': 'Evening', 'activity': 'Shibuya Crossing & Hachiko Statue', 'duration': '2 hours', 'cost': 'Free'},
                {'day': 2, 'time': 'Morning', 'activity': 'Tsukiji Outer Market food tour', 'duration': '3 hours', 'cost': 'Low'},
                {'day': 2, 'time': 'Afternoon', 'activity': 'Imperial Palace East Gardens', 'duration': '2 hours', 'cost': 'Free'},
                {'day': 2, 'time': 'Evening', 'activity': 'Shinjuku Golden Gai bar hopping', 'duration': '3 hours', 'cost': 'Medium'},
                {'day': 3, 'time': 'Morning', 'activity': 'Meiji Shrine & Yoyogi Park', 'duration': '3 hours', 'cost': 'Free'},
                {'day': 3, 'time': 'Afternoon', 'activity': 'Harajuku fashion district exploration', 'duration': '3 hours', 'cost': 'Low'},
                {'day': 4, 'time': 'All Day', 'activity': 'Day trip to Mount Fuji & Hakone', 'duration': '10 hours', 'cost': 'High'},
                {'day': 5, 'time': 'Morning', 'activity': 'Akihabara electronics & anime shopping', 'duration': '3 hours', 'cost': 'Medium'},
                {'day': 5, 'time': 'Afternoon', 'activity': 'Final sushi meal & departure', 'duration': '3 hours', 'cost': 'Medium'}
            ],
            'budget_tips': {
                'low': 'Convenience store meals, free temples, walking tours',
                'medium': 'Mix of street food and casual restaurants, JR Pass',
                'high': 'Fine dining, private guides, luxury ryokan stays'
            },
            'must_try_foods': ['Sushi', 'Ramen', 'Takoyaki', 'Matcha treats', 'Wagyu beef'],
            'ai_insights': {
                'best_season': 'Spring (March-May) for cherry blossoms or Fall (September-November)',
                'ideal_duration': '5-7 days',
                'travel_style': f"Perfect for {trip_type} enthusiasts",
                'pro_tip': 'Get a JR Pass for unlimited train travel'
            }
        }
    }
    
    base_itinerary = itinerary_templates.get(destination, {
        'description': f'Beautiful {destination} - A perfect destination for your group trip!',
        'activities': [
            {'day': 1, 'time': 'Morning', 'activity': 'Explore local attractions', 'duration': '3 hours', 'cost': 'Medium'},
            {'day': 1, 'time': 'Afternoon', 'activity': 'Visit historical sites', 'duration': '4 hours', 'cost': 'Medium'},
            {'day': 1, 'time': 'Evening', 'activity': 'Enjoy local cuisine', 'duration': '3 hours', 'cost': 'High'},
            {'day': 2, 'time': 'Morning', 'activity': 'Cultural experiences', 'duration': '3 hours', 'cost': 'Low'},
            {'day': 2, 'time': 'Afternoon', 'activity': 'Shopping & local markets', 'duration': '3 hours', 'cost': 'Medium'},
            {'day': 3, 'time': 'All Day', 'activity': 'Day trip to nearby attractions', 'duration': '8 hours', 'cost': 'High'}
        ],
        'budget_tips': {
            'low': 'Look for free activities, local transportation, street food',
            'medium': 'Mix of paid and free activities, moderate dining',
            'high': 'Luxury experiences, fine dining, private tours'
        },
        'must_try_foods': ['Local specialties', 'Traditional dishes', 'Street food', 'Regional desserts'],
        'ai_insights': {
            'best_season': 'Year-round destination',
            'ideal_duration': '5-7 days',
            'travel_style': f"Perfect for {trip_type} enthusiasts",
            'pro_tip': 'Book attractions in advance'
        }
    })
    
    return base_itinerary

# REAL-TIME API ROUTES
@app.route('/api/votes/<int:trip_id>')
def api_votes(trip_id):
    trip = trips.get(trip_id)
    if not trip:
        return jsonify({'error': 'Trip not found'})
    
    return jsonify({
        'current_votes': len(trip.get('voted', [])),
        'total_members': len(trip.get('members', [])),
        'last_voter': trip.get('voted', [])[-1] if trip.get('voted') else None
    })

@app.route('/api/chat/<int:trip_id>', methods=['GET', 'POST'])
def api_chat(trip_id):
    trip = trips.get(trip_id)
    if not trip:
        return jsonify({'error': 'Trip not found'}), 404

    if request.method == 'POST':
        data = request.get_json() or {}
        user = data.get('user')
        text = data.get('text')
        msg_type = data.get('type', 'message')

        if not user or not isinstance(user, str) or user.strip() == '':
            return jsonify({'error': 'Invalid user'}), 400
        if not text or not isinstance(text, str) or text.strip() == '':
            return jsonify({'error': 'Invalid text'}), 400
        if user not in trip.get('members', []):
            return jsonify({'error': 'User is not a member of this trip'}), 403

        message = {
            'user': user,
            'text': text.strip(),
            'timestamp': datetime.now().strftime('%H:%M'),
            'type': msg_type,
            'source': 'member',
            'verified': True
        }
        if trip_id not in trip_chats:
            trip_chats[trip_id] = []
        trip_chats[trip_id].append(message)
        if len(trip_chats[trip_id]) > 100:
            trip_chats[trip_id] = trip_chats[trip_id][-100:]
        return jsonify({'status': 'success', 'message': message})
    else:
        return jsonify({
            'messages': trip_chats.get(trip_id, []),
            'trip_name': trip.get('name', 'Unknown Trip')
        })

@app.route('/api/activities/<int:trip_id>', methods=['GET', 'POST'])
def api_activities(trip_id):
    if request.method == 'POST':
        data = request.json
        activity = {
            'id': len(trip_activities.get(trip_id, [])),
            'title': data['title'],
            'description': data.get('description', ''),
            'category': data['category'],
            'votes': 0,
            'added_by': data['user'],
            'timestamp': datetime.now().isoformat()
        }
        
        if trip_id not in trip_activities:
            trip_activities[trip_id] = []
        trip_activities[trip_id].append(activity)
        
        return jsonify({'status': 'success', 'activity': activity})
    
    else:
        return jsonify({
            'activities': trip_activities.get(trip_id, []),
            'trip_name': trips.get(trip_id, {}).get('name', 'Unknown Trip')
        })

@app.route('/api/reactions/<int:trip_id>', methods=['POST'])
def api_reactions(trip_id):
    data = request.json
    destination = data['destination']
    reaction = data['reaction']
    user = data['user']
    
    if trip_id not in trip_reactions:
        trip_reactions[trip_id] = {}
    
    if destination not in trip_reactions[trip_id]:
        trip_reactions[trip_id][destination] = []
    
    trip_reactions[trip_id][destination] = [
        r for r in trip_reactions[trip_id][destination] 
        if r['user'] != user
    ]
    
    trip_reactions[trip_id][destination].append({
        'user': user,
        'reaction': reaction,
        'timestamp': datetime.now().isoformat()
    })
    
    return jsonify({'status': 'success'})

@app.route('/api/vote_activity/<int:trip_id>/<int:activity_id>', methods=['POST'])
def api_vote_activity(trip_id, activity_id):
    if trip_id in trip_activities and activity_id < len(trip_activities[trip_id]):
        trip_activities[trip_id][activity_id]['votes'] += 1
        return jsonify({'status': 'success', 'new_count': trip_activities[trip_id][activity_id]['votes']})
    
    return jsonify({'error': 'Activity not found'})

@app.route('/api/add_activity/<int:trip_id>', methods=['POST'])
def api_add_activity(trip_id):
    data = request.json
    activity = {
        'id': len(trip_activities.get(trip_id, [])),
        'title': data['title'],
        'description': data.get('description', ''),
        'day': data['day'],
        'time': data.get('time', 'Flexible'),
        'added_by': data['user'],
        'votes': 1,
        'timestamp': datetime.now().isoformat(),
        'type': 'custom'
    }
    
    if trip_id not in trip_activities:
        trip_activities[trip_id] = []
    
    trip_activities[trip_id].append(activity)
    
    return jsonify({'status': 'success', 'activity': activity})

@app.route('/api/get_custom_activities/<int:trip_id>')
def api_get_custom_activities(trip_id):
    return jsonify({
        'activities': trip_activities.get(trip_id, []),
        'trip_name': trips.get(trip_id, {}).get('name', 'Unknown Trip')
    })

@app.route('/api/vote_custom_activity/<int:trip_id>/<int:activity_id>', methods=['POST'])
def api_vote_custom_activity(trip_id, activity_id):
    if trip_id in trip_activities and activity_id < len(trip_activities[trip_id]):
        trip_activities[trip_id][activity_id]['votes'] += 1
        return jsonify({
            'status': 'success', 
            'new_count': trip_activities[trip_id][activity_id]['votes']
        })
    
    return jsonify({'error': 'Activity not found'})

# TRANSPORT OPTIMIZATION API ROUTES (SINGLE DEFINITION)
@app.route('/api/optimize_transport/<int:trip_id>', methods=['POST'])
def api_optimize_transport(trip_id):
    """API for travel mode optimization with variety"""
    try:
        data = request.json
        preferences = data.get('preferences', {'priority': 'balanced'})
        
        trip = trips.get(trip_id)
        if not trip:
            return jsonify({'error': 'Trip not found'}), 404
        
        winner = trip.get('winner')
        if not winner or winner == "No votes yet":
            return jsonify({'error': 'No winning destination yet'}), 400
        
        itinerary = trip_itineraries.get(trip_id, {})
        if not itinerary:
            return jsonify({'error': 'Itinerary not found. Please generate itinerary first.'}), 400
        
        if not itinerary.get('activities'):
            return jsonify({'error': 'No activities found in itinerary'}), 400
        
        print(f"Optimizing transport for {winner} with {len(itinerary['activities'])} activities")
        
        transport_plan = optimize_complete_itinerary(
            itinerary, 
            len(trip['members']),
            trip['budget_level'],
            winner,
            preferences
        )
        
        trip_transport_plans[trip_id] = transport_plan
        
        return jsonify({
            'status': 'success',
            'transport_plan': transport_plan,
            'preferences': preferences
        })
        
    except Exception as e:
        print(f"Error in transport optimization: {str(e)}")
        return jsonify({
            'error': f'Transport optimization failed: {str(e)}'
        }), 500

@app.route('/api/get_transport_plan/<int:trip_id>')
def api_get_transport_plan(trip_id):
    transport_plan = trip_transport_plans.get(trip_id)
    if not transport_plan:
        return jsonify({'error': 'Transport plan not found'})
    
    return jsonify({
        'status': 'success',
        'transport_plan': transport_plan
    })

# MAIN ROUTES
@app.route('/itinerary/<int:trip_id>')
def itinerary(trip_id):
    trip = trips.get(trip_id)
    if not trip:
        return "Trip not found!"
    
    winner = trip.get('winner')
    
    if trip_id not in trip_itineraries and winner and winner != "No votes yet":
        itinerary_data = generate_itinerary(
            destination=winner,
            budget_level=trip.get('budget_level', 'medium'),
            trip_type=trip.get('trip_type', 'culture')
        )
        trip_itineraries[trip_id] = itinerary_data
    else:
        itinerary_data = trip_itineraries.get(trip_id, {})
    
    if not itinerary_data:
        itinerary_data = {
            'description': f'Explore the beautiful {winner} with your group!',
            'activities': [],
            'budget_tips': {
                'low': 'Look for free activities and local transportation',
                'medium': 'Mix of paid and free experiences',
                'high': 'Premium experiences and fine dining'
            },
            'must_try_foods': ['Local specialties', 'Traditional dishes'],
            'ai_insights': {
                'best_season': 'Year-round destination',
                'ideal_duration': '5-7 days',
                'travel_style': f'Perfect for {trip.get("trip_type", "culture")} enthusiasts',
                'pro_tip': 'Book attractions in advance'
            }
        }
    
    transport_plan = trip_transport_plans.get(trip_id, {})
    
    return render_template('itinerary.html',
                         trip=trip,
                         trip_id=trip_id,
                         winner=winner,
                         itinerary=itinerary_data,
                         transport_plan=transport_plan)

@app.route('/api/generate_itinerary/<int:trip_id>')
def api_generate_itinerary(trip_id):
    trip = trips.get(trip_id)
    if not trip:
        return jsonify({'error': 'Trip not found'})
    
    winner = trip.get('winner')
    if not winner or winner == "No votes yet":
        return jsonify({'error': 'No winning destination yet'})
    
    itinerary_data = generate_itinerary(
        destination=winner,
        budget_level=trip.get('budget_level', 'medium'),
        trip_type=trip.get('trip_type', 'culture')
    )
    
    trip_itineraries[trip_id] = itinerary_data
    
    return jsonify({
        'status': 'success',
        'itinerary': itinerary_data
    })

@app.route('/collaborate/<int:trip_id>')
def collaborate(trip_id):
    trip = trips.get(trip_id)
    if not trip:
        return "Trip not found!"
    
    return render_template('collaborate.html', 
                         trip=trip, 
                         trip_id=trip_id)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/create', methods=['GET', 'POST'])
def create_trip():
    global current_id
    
    if request.method == 'POST':
        trip_name = request.form['trip_name']
        members = request.form['members']
        budget_level = request.form.get('budget_level', 'medium')
        travel_season = request.form['travel_season']
        trip_type = request.form['trip_type']
        
        trip_id = current_id
        current_id += 1
        
        budget_filtered = filter_by_budget(DESTINATIONS, budget_level)
        season_filtered = filter_by_season(budget_filtered, travel_season)
        filtered_destinations = filter_by_trip_type(season_filtered, trip_type)
        
        if not filtered_destinations:
            filtered_destinations = budget_filtered[:4]
        
        trips[trip_id] = {
            'name': trip_name,
            'members': [m.strip() for m in members.split(',')],
            'budget_level': budget_level,
            'travel_season': travel_season,
            'trip_type': trip_type,
            'destinations': filtered_destinations,
            'votes': {},
            'voted': [],
            'winner': "No votes yet",
            'created_at': datetime.now().isoformat()
        }
        
        return redirect(url_for('vote', trip_id=trip_id))
    
    return render_template('create.html')

@app.route('/vote/<int:trip_id>')
def vote(trip_id):
    trip = trips.get(trip_id)
    if not trip:
        return "Trip not found!"
    
    destinations_list = trip['destinations']
    
    ai_recommendations = [
        (dest, 8.5 - i * 0.5) for i, dest in enumerate(destinations_list[:4])
    ]
    
    return render_template('vote.html',
                         trip=trip,
                         trip_id=trip_id,
                         destinations=destinations_list,
                         ai_recommendations=ai_recommendations)

@app.route('/results/<int:trip_id>')
def results(trip_id):
    trip = trips.get(trip_id)
    if not trip:
        return "Trip not found!"
    
    winner, points = calculate_winner(trip.get('votes', {}), trip['destinations'])
    trip['winner'] = winner
    trip['points'] = points
    
    predictions = predict_group_satisfaction(trip.get('votes', {}), winner)
    analytics = analyze_voting_patterns(trip.get('votes', {}))
    achievements = check_achievements(trip, trip.get('votes', {}), winner)
    
    return render_template('results.html',
                         trip=trip,
                         trip_id=trip_id,
                         winner=winner,
                         points=points,
                         predictions=predictions,
                         analytics=analytics,
                         achievements=achievements,
                         total_members=len(trip['members']),
                         total_voters=len(trip.get('voted', [])),
                         DESTINATION_IMAGES=DESTINATION_IMAGES,
                         TRIP_ACHIEVEMENTS=TRIP_ACHIEVEMENTS)

@app.route('/trips')
def list_trips():
    items = [(tid, trip.get('name'), trip.get('created_at')) for tid, trip in trips.items()]
    html = "<h2>Trips (id - name)</h2><ul>"
    for tid, name, created in items:
        html += f"<li><strong>{tid}</strong> - {name} (created: {created}) - <a href='/vote/{tid}'>Open vote</a> - <a href='/share/{tid}'>Share</a></li>"
    html += "</ul><p><a href='/'>Home</a></p>"
    return html

@app.route('/submit_vote/<int:trip_id>', methods=['GET', 'POST'])
def submit_vote(trip_id):
    trip = trips.get(trip_id)
    if not trip:
        return "Trip not found!", 404
    
    if request.method == 'POST':
        voter_name = request.form.get('voter_name')
        rank1 = request.form.get('rank1')
        rank2 = request.form.get('rank2')
        rank3 = request.form.get('rank3')
        
        if voter_name not in trip['members']:
            return "You are not a member of this trip!", 403
        
        if voter_name in trip.get('voted', []):
            return f'''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Already Voted</title>
                <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
            </head>
            <body class="bg-light">
                <div class="container mt-5">
                    <div class="row justify-content-center">
                        <div class="col-md-6">
                            <div class="card shadow">
                                <div class="card-body text-center p-5">
                                    <h1 class="text-warning">⚠️ Already Voted</h1>
                                    <p class="lead">You have already submitted your vote for this trip.</p>
                                    <a href="/results/{trip_id}" class="btn btn-success">📊 View Results</a>
                                    <a href="/" class="btn btn-outline-secondary">🏠 Home</a>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </body>
            </html>
            ''', 400
        
        if 'votes' not in trip:
            trip['votes'] = {}
        
        trip['votes'][voter_name] = [rank1, rank2, rank3]
        
        if 'voted' not in trip:
            trip['voted'] = []
        trip['voted'].append(voter_name)
        
        return f'''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Vote Submitted</title>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        </head>
        <body class="bg-light">
            <div class="container mt-5">
                <div class="row justify-content-center">
                    <div class="col-md-6">
                        <div class="card shadow">
                            <div class="card-body text-center p-5">
                                <h1 class="text-success">✅ Vote Submitted!</h1>
                                <p class="lead">Thanks for voting, <strong>{voter_name}</strong>!</p>
                                <div class="alert alert-info">
                                    <h5>Your Votes:</h5>
                                    <p>🥇 1st: {rank1}</p>
                                    <p>🥈 2nd: {rank2}</p>
                                    <p>🥉 3rd: {rank3}</p>
                                </div>
                                <a href="/vote/{trip_id}" class="btn btn-primary">← Back to Voting</a>
                                <a href="/results/{trip_id}" class="btn btn-success">📊 View Results</a>
                                <a href="/" class="btn btn-outline-secondary">🏠 Home</a>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </body>
        </html>
        '''
    else:
        return redirect(f'/vote/{trip_id}')

import os

def get_trip_link(trip_id):
    public_base = os.environ.get('PUBLIC_BASE_URL')
    print("[DEBUG] PUBLIC_BASE_URL =", public_base)
    if public_base:
        base = public_base.rstrip('/')
    else:
        base = request.host_url.rstrip('/')
    return f"{base}/vote/{trip_id}"

@app.route('/share/<int:trip_id>')
def share_trip(trip_id):
    trip = trips.get(trip_id)
    if not trip:
        return "Trip not found!", 404

    vote_url = get_trip_link(trip_id)
    encoded_url = quote_plus(vote_url)
    qr_url = f"https://chart.googleapis.com/chart?chs=300x300&cht=qr&chl={encoded_url}"

    whatsapp_link = f"https://api.whatsapp.com/send?text={encoded_url}"
    telegram_link = f"https://t.me/share/url?url={encoded_url}&text={quote_plus('Join our trip vote!')}"
    mailto_link = f"mailto:?subject={quote_plus('Join our trip vote')}&body={encoded_url}"

    return render_template('share.html',
                           trip=trip,
                           trip_id=trip_id,
                           vote_url=vote_url,
                           qr_url=qr_url,
                           whatsapp_link=whatsapp_link,
                           telegram_link=telegram_link,
                           mailto_link=mailto_link)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)