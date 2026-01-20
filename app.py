from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
import pickle
import os
import numpy as np
import pandas as pd
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import pymongo
from bson import ObjectId

app = Flask(__name__, static_folder='.', static_url_path='')
app.secret_key = 'your-secret-key-change-in-production'
CORS(app)

try:
    from config import MONGO_URI, MONGO_DB_NAME
    print("[OK] Using MongoDB configuration from config.py")
except Exception:
    MONGO_URI = 'mongodb://localhost:27017/'
    MONGO_DB_NAME = 'animal_health_db'
    print("[WARNING] Using default MongoDB config. Consider creating config.py for better security.")

mongo_client = pymongo.MongoClient(MONGO_URI)
db = mongo_client[MONGO_DB_NAME]

def init_db():
    """Initialize MongoDB collections and indexes"""
    try:
        db.users.create_index('email', unique=True)
        db.users.create_index('username', unique=True)
        db.predictions.create_index('user_id')
        db.predictions.create_index('created_at')
        db.contact_messages.create_index('email')
        db.contact_messages.create_index('created_at')
        print("[OK] MongoDB indexes ensured successfully!")
    except Exception as e:
        print(f"[ERROR] MongoDB initialization error: {e}")
        import traceback
        traceback.print_exc()

# Load ML model
# Get the directory where this script is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, 'project3_code.pkl')
model = None

def load_model():
    """Load the ML model"""
    global model
    print(f"Looking for model at: {MODEL_PATH}")
    if os.path.exists(MODEL_PATH):
        try:
            with open(MODEL_PATH, 'rb') as f:
                model = pickle.load(f)
            print("[OK] Model loaded successfully!")
            print(f"Model type: {type(model)}")
            # Check if model has feature names or other attributes
            if hasattr(model, 'feature_names_in_'):
                print(f"Model expects {len(model.feature_names_in_)} features: {model.feature_names_in_}")
            if hasattr(model, 'classes_'):
                print(f"Model can predict {len(model.classes_)} classes")
        except Exception as e:
            print(f"[ERROR] Error loading model: {e}")
            import traceback
            traceback.print_exc()
            model = None
    else:
        print(f"[ERROR] Model file not found at {MODEL_PATH}")
        print(f"Current directory: {os.getcwd()}")
        print(f"Files in directory: {os.listdir(BASE_DIR)}")

# Initialize database and load model on startup
init_db()
load_model()

# Routes
@app.route('/')
def index():
    """Serve the main HTML page"""
    return app.send_static_file('index.html')

@app.route('/api/signup', methods=['POST'])
def signup():
    """Handle user registration"""
    try:
        data = request.json
        email = data.get('email')
        username = data.get('username')
        password = data.get('password')
        
        if not username or not email or not password:
            return jsonify({'success': False, 'message': 'Username, email and password are required'}), 400
        
        existing = db.users.find_one({'$or': [{'email': email}, {'username': username}]})
        if existing:
            return jsonify({'success': False, 'message': 'Email already registered'}), 400
        
        hashed_password = generate_password_hash(password)
        doc = {
            'email': email,
            'username': username,
            'password': hashed_password,
            'created_at': datetime.utcnow()
        }
        result = db.users.insert_one(doc)
        user_id = str(result.inserted_id)
        
        session['user_id'] = user_id
        session['email'] = email
        session['username'] = username
        
        return jsonify({'success': True, 'message': 'Account created successfully', 'username': session.get('username')}), 201
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/login', methods=['POST'])
def login():
    """Handle user login"""
    try:
        data = request.json
        identifier = data.get('identifier')
        password = data.get('password')
        
        if not identifier or not password:
            return jsonify({'success': False, 'message': 'Username or email and password are required'}), 400
        
        user = db.users.find_one({'$or': [{'email': identifier}, {'username': identifier}]})
        
        if user and check_password_hash(user.get('password', ''), password):
            session['user_id'] = str(user['_id'])
            session['email'] = user.get('email')
            session['username'] = user.get('username')
            return jsonify({'success': True, 'message': 'Login successful', 'username': session.get('username')}), 200
        else:
            return jsonify({'success': False, 'message': 'Invalid email or password'}), 401
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/logout', methods=['POST'])
def logout():
    """Handle user logout"""
    session.clear()
    return jsonify({'success': True, 'message': 'Logged out successfully'}), 200

@app.route('/api/check-session', methods=['GET'])
def check_session():
    """Check if user is logged in"""
    if 'user_id' in session:
        return jsonify({'logged_in': True, 'email': session.get('email'), 'username': session.get('username')}), 200
    return jsonify({'logged_in': False}), 200

@app.route('/api/contact', methods=['POST'])
def contact():
    """Handle contact form submissions"""
    try:
        data = request.json
        name = data.get('name')
        email = data.get('email')
        phone = data.get('phone', '')
        message = data.get('message')
        
        if not name or not email or not message:
            return jsonify({'success': False, 'message': 'Name, email, and message are required'}), 400
        
        db.contact_messages.insert_one({
            'name': name,
            'email': email,
            'phone': phone,
            'message': message,
            'created_at': datetime.utcnow()
        })
        
        return jsonify({'success': True, 'message': 'Thank you! We will get back to you soon.'}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/predict', methods=['POST'])
def predict():
    """Handle disease prediction"""
    try:
        if 'user_id' not in session:
            return jsonify({'success': False, 'message': 'Please login first'}), 401
        
        data = request.json
        user_id = session['user_id']
        
        # Extract form data
        animal_type = data.get('animalType')
        breed = data.get('breed')
        gender = data.get('gender')
        age = data.get('age') or 0
        weight = float(data.get('weight', 0))
        duration = int(data.get('duration', 0))
        appetite_loss = data.get('appetiteLoss')
        vomiting = data.get('vomiting')
        diarrhea = data.get('diarrhea')
        coughing = data.get('coughing')
        labored_breathing = data.get('laboredBreathing')
        lameness = data.get('lameness')
        skin_lesions = data.get('skinLesions')
        nasal_discharge = data.get('nasalDischarge')
        eye_discharge = data.get('eyeDischarge')
        body_temperature = data.get('bodyTemperature')
        heart_rate = data.get('heartRate')
        
        # Make prediction
        predicted_disease = "Unknown"
        if model:
            try:
                print("\n" + "="*50)
                print("ATTEMPTING PREDICTION")
                print("="*50)
                
                # Prepare DataFrame matching the CSV structure exactly
                # CSV format: Animal_Type,Breed,Age,Gender,Weight,Symptom_1,Symptom_2,Symptom_3,Symptom_4,Duration,
                # Appetite_Loss,Vomiting,Diarrhea,Coughing,Labored_Breathing,Lameness,Skin_Lesions,
                # Nasal_Discharge,Eye_Discharge,Body_Temperature,Heart_Rate
                
                # Determine symptoms based on user input
                symptom_list = []
                if appetite_loss.lower() == 'yes':
                    symptom_list.append('Appetite Loss')
                if vomiting.lower() == 'yes':
                    symptom_list.append('Vomiting')
                if diarrhea.lower() == 'yes':
                    symptom_list.append('Diarrhea')
                if coughing.lower() == 'yes':
                    symptom_list.append('Coughing')
                if labored_breathing.lower() == 'yes':
                    symptom_list.append('Labored Breathing')
                if lameness.lower() == 'yes':
                    symptom_list.append('Lameness')
                if skin_lesions.lower() == 'yes':
                    symptom_list.append('Skin Lesions')
                if nasal_discharge.lower() == 'yes':
                    symptom_list.append('Nasal Discharge')
                if eye_discharge.lower() == 'yes':
                    symptom_list.append('Eye Discharge')
                
                # Fill symptoms (need 4 symptoms)
                while len(symptom_list) < 4:
                    symptom_list.append('None')
                
                # Format body temperature and heart rate
                temp_value = "Normal"
                if body_temperature.lower() == 'high':
                    temp_value = "40.0°C"
                elif body_temperature.lower() == 'low':
                    temp_value = "37.0°C"
                else:
                    temp_value = "38.5°C"
                
                hr_value = "Normal"
                if heart_rate.lower() == 'high':
                    hr_value = "150"
                elif heart_rate.lower() == 'low':
                    hr_value = "80"
                else:
                    hr_value = "120"
                
                # Create DataFrame with all features matching CSV columns exactly
                input_data = {
                    'Animal_Type': [animal_type.capitalize()],
                    'Breed': [breed.replace('_', ' ').title()],
                    'Age': [int(age) if age and str(age).isdigit() else 2],
                    'Gender': [gender.capitalize()],
                    'Weight': [float(weight)],
                    'Symptom_1': [symptom_list[0] if len(symptom_list) > 0 else 'Fever'],
                    'Symptom_2': [symptom_list[1] if len(symptom_list) > 1 else 'Lethargy'],
                    'Symptom_3': [symptom_list[2] if len(symptom_list) > 2 else 'None'],
                    'Symptom_4': [symptom_list[3] if len(symptom_list) > 3 else 'None'],
                    'Duration': [f"{duration} days"],
                    'Appetite_Loss': ['Yes' if appetite_loss.lower() == 'yes' else 'No'],
                    'Vomiting': ['Yes' if vomiting.lower() == 'yes' else 'No'],
                    'Diarrhea': ['Yes' if diarrhea.lower() == 'yes' else 'No'],
                    'Coughing': ['Yes' if coughing.lower() == 'yes' else 'No'],
                    'Labored_Breathing': ['Yes' if labored_breathing.lower() == 'yes' else 'No'],
                    'Lameness': ['Yes' if lameness.lower() == 'yes' else 'No'],
                    'Skin_Lesions': ['Yes' if skin_lesions.lower() == 'yes' else 'No'],
                    'Nasal_Discharge': ['Yes' if nasal_discharge.lower() == 'yes' else 'No'],
                    'Eye_Discharge': ['Yes' if eye_discharge.lower() == 'yes' else 'No'],
                    'Body_Temperature': [temp_value],
                    'Heart_Rate': [hr_value]
                }
                
                df = pd.DataFrame(input_data)
                print(f"Input DataFrame shape: {df.shape}")
                print(f"Input DataFrame columns: {list(df.columns)}")
                print(f"Input DataFrame:\n{df}")
                
                # Prepare features in the exact format the model expects (141 features)
                features = prepare_features_for_model(
                    animal_type, breed, gender, age, weight, duration,
                    appetite_loss, vomiting, diarrhea, coughing, labored_breathing,
                    lameness, skin_lesions, nasal_discharge, eye_discharge,
                    body_temperature, heart_rate
                )
                
                # Convert to numpy array
                features_array = np.array(features).reshape(1, -1)
                print(f"Features array shape: {features_array.shape}")
                print(f"Expected features: {len(model.feature_names_in_) if hasattr(model, 'feature_names_in_') else 'unknown'}")
                
                # Make prediction using ML model
                prediction = model.predict(features_array)
                print(f"[OK] ML Model Prediction successful!")
                print(f"Raw prediction: {prediction}")
                print(f"Prediction type: {type(prediction)}")
                
                # Handle prediction output
                if isinstance(prediction, np.ndarray):
                    if len(prediction.shape) > 1:
                        predicted_disease = str(prediction[0][0]) if prediction.shape[1] > 0 else str(prediction[0])
                    else:
                        predicted_disease = str(prediction[0])
                else:
                    predicted_disease = str(prediction)
                
                # Clean up the prediction string
                predicted_disease = predicted_disease.strip()
                print(f"Final predicted disease: {predicted_disease}")
                print("="*50 + "\n")
                    
            except Exception as e:
                print(f"\n[ERROR] PREDICTION ERROR: {e}")
                import traceback
                traceback.print_exc()
                print("="*50)
                # Fallback prediction based on symptoms
                predicted_disease = predict_fallback(
                    appetite_loss, vomiting, diarrhea, coughing, labored_breathing
                )
                print(f"Using fallback prediction: {predicted_disease}\n")
        else:
            print("[ERROR] Model not loaded, using fallback")
            # Fallback prediction if model not loaded
            predicted_disease = predict_fallback(
                appetite_loss, vomiting, diarrhea, coughing, labored_breathing
            )
        
        # Save prediction to database (MongoDB)
        try:
            uid = ObjectId(session['user_id'])
        except Exception:
            uid = session['user_id']
        db.predictions.insert_one({
            'user_id': uid,
            'animal_type': animal_type,
            'breed': breed,
            'gender': gender,
            'age': int(age) if isinstance(age, (int, float)) or (isinstance(age, str) and age.isdigit()) else age,
            'weight': float(weight) if weight is not None else None,
            'duration': int(duration) if isinstance(duration, (int, float)) or (isinstance(duration, str) and str(duration).isdigit()) else duration,
            'appetite_loss': appetite_loss,
            'vomiting': vomiting,
            'diarrhea': diarrhea,
            'coughing': coughing,
            'labored_breathing': labored_breathing,
            'lameness': lameness,
            'skin_lesions': skin_lesions,
            'nasal_discharge': nasal_discharge,
            'eye_discharge': eye_discharge,
            'body_temperature': body_temperature,
            'heart_rate': heart_rate,
            'predicted_disease': predicted_disease,
            'created_at': datetime.utcnow()
        })
        
        return jsonify({
            'success': True,
            'prediction': predicted_disease,
            'message': f'Prediction successful! Predicted disease: {predicted_disease}'
        }), 200
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/predictions/history', methods=['GET'])
def predictions_history():
    try:
        if 'user_id' not in session:
            return jsonify({'success': False, 'message': 'Please login first'}), 401
        try:
            uid = ObjectId(session['user_id'])
        except Exception:
            uid = session['user_id']
        cursor = db.predictions.find({'user_id': uid}).sort('created_at', -1).limit(50)
        items = []
        for r in cursor:
            items.append({
                'id': str(r.get('_id')),
                'animal_type': r.get('animal_type'),
                'breed': r.get('breed'),
                'gender': r.get('gender'),
                'age': r.get('age'),
                'weight': float(r.get('weight')) if r.get('weight') is not None else None,
                'duration': r.get('duration'),
                'appetite_loss': r.get('appetite_loss'),
                'vomiting': r.get('vomiting'),
                'diarrhea': r.get('diarrhea'),
                'coughing': r.get('coughing'),
                'labored_breathing': r.get('labored_breathing'),
                'lameness': r.get('lameness'),
                'skin_lesions': r.get('skin_lesions'),
                'nasal_discharge': r.get('nasal_discharge'),
                'eye_discharge': r.get('eye_discharge'),
                'body_temperature': r.get('body_temperature'),
                'heart_rate': r.get('heart_rate'),
                'predicted_disease': r.get('predicted_disease'),
                'created_at': r.get('created_at').isoformat() if r.get('created_at') else None
            })
        return jsonify({'success': True, 'items': items}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

def prepare_features_for_model(animal_type, breed, gender, age, weight, duration,
                                appetite_loss, vomiting, diarrhea, coughing, labored_breathing,
                                lameness, skin_lesions, nasal_discharge, eye_discharge,
                                body_temperature, heart_rate):
    """
    Prepare features in the exact format the ML model expects (141 features)
    Model expects: Age, Gender, Weight, symptoms, normalized temp/hr, duration, 
    then one-hot encoded Animal_Type, then one-hot encoded Breed
    """
    
    # Get model's expected feature names if available
    if model and hasattr(model, 'feature_names_in_'):
        feature_names = list(model.feature_names_in_)
    else:
        # Default feature order based on model structure
        feature_names = None
    
    # Initialize feature vector (141 features)
    features = [0.0] * 141
    
    # Map feature names to indices if available
    if feature_names:
        feature_dict = {name: idx for idx, name in enumerate(feature_names)}
        
        # Basic features
        if 'Age' in feature_dict:
            features[feature_dict['Age']] = float(age) if age else 2.0
        
        if 'Gender' in feature_dict:
            features[feature_dict['Gender']] = 1.0 if gender.lower() == 'male' else 0.0
        
        if 'Weight' in feature_dict:
            features[feature_dict['Weight']] = float(weight)
        
        if 'Duration_Days' in feature_dict:
            features[feature_dict['Duration_Days']] = float(duration)
        
        # Symptoms (binary)
        symptom_map = {
            'Appetite_Loss': appetite_loss,
            'Vomiting': vomiting,
            'Diarrhea': diarrhea,
            'Coughing': coughing,
            'Labored_Breathing': labored_breathing,
            'Lameness': lameness,
            'Skin_Lesions': skin_lesions,
            'Nasal_Discharge': nasal_discharge,
            'Eye_Discharge': eye_discharge
        }
        
        for symptom_name, symptom_value in symptom_map.items():
            if symptom_name in feature_dict:
                features[feature_dict[symptom_name]] = 1.0 if symptom_value.lower() == 'yes' else 0.0
        
        # Normalized temperature and heart rate
        if 'Body_Temperature_Normalized' in feature_dict:
            if body_temperature.lower() == 'high':
                features[feature_dict['Body_Temperature_Normalized']] = 1.0
            elif body_temperature.lower() == 'low':
                features[feature_dict['Body_Temperature_Normalized']] = -1.0
            else:
                features[feature_dict['Body_Temperature_Normalized']] = 0.0
        
        if 'Heart_Rate_Normalized' in feature_dict:
            if heart_rate.lower() == 'high':
                features[feature_dict['Heart_Rate_Normalized']] = 1.0
            elif heart_rate.lower() == 'low':
                features[feature_dict['Heart_Rate_Normalized']] = -1.0
            else:
                features[feature_dict['Heart_Rate_Normalized']] = 0.0
        
        # One-hot encode Animal_Type
        animal_type_cap = animal_type.capitalize()
        animal_type_col = f'Animal_Type_{animal_type_cap}'
        if animal_type_col in feature_dict:
            features[feature_dict[animal_type_col]] = 1.0
        
        # One-hot encode Breed
        breed_formatted = breed.replace('_', ' ').title()
        breed_col = f'Breed_{breed_formatted}'
        if breed_col in feature_dict:
            features[feature_dict[breed_col]] = 1.0
    
    else:
        # Fallback: use positional encoding if feature names not available
        # This is a simplified version - may need adjustment
        features[0] = float(age) if age else 2.0  # Age
        features[1] = 1.0 if gender.lower() == 'male' else 0.0  # Gender
        features[2] = float(weight)  # Weight
        features[3] = 1.0 if appetite_loss.lower() == 'yes' else 0.0
        features[4] = 1.0 if vomiting.lower() == 'yes' else 0.0
        features[5] = 1.0 if diarrhea.lower() == 'yes' else 0.0
        features[6] = 1.0 if coughing.lower() == 'yes' else 0.0
        features[7] = 1.0 if labored_breathing.lower() == 'yes' else 0.0
        features[8] = 1.0 if lameness.lower() == 'yes' else 0.0
        features[9] = 1.0 if skin_lesions.lower() == 'yes' else 0.0
        features[10] = 1.0 if nasal_discharge.lower() == 'yes' else 0.0
        features[11] = 1.0 if eye_discharge.lower() == 'yes' else 0.0
        # Temperature and heart rate normalized
        if body_temperature.lower() == 'high':
            features[12] = 1.0
        elif body_temperature.lower() == 'low':
            features[12] = -1.0
        if heart_rate.lower() == 'high':
            features[13] = 1.0
        elif heart_rate.lower() == 'low':
            features[13] = -1.0
        features[14] = float(duration)  # Duration_Days
    
    return features

def prepare_features(animal_type, breed, gender, age, weight, duration,
                     appetite_loss, vomiting, diarrhea, coughing, labored_breathing,
                     lameness, skin_lesions, nasal_discharge, eye_discharge,
                     body_temperature, heart_rate):
    """Legacy function - redirects to prepare_features_for_model"""
    return prepare_features_for_model(
        animal_type, breed, gender, age, weight, duration,
        appetite_loss, vomiting, diarrhea, coughing, labored_breathing,
        lameness, skin_lesions, nasal_discharge, eye_discharge,
        body_temperature, heart_rate
    )

def predict_fallback(appetite_loss, vomiting, diarrhea, coughing, labored_breathing):
    """Fallback prediction based on symptoms"""
    # More detailed symptom-based predictions
    symptoms_count = sum([
        1 if appetite_loss.lower() == 'yes' else 0,
        1 if vomiting.lower() == 'yes' else 0,
        1 if diarrhea.lower() == 'yes' else 0,
        1 if coughing.lower() == 'yes' else 0,
        1 if labored_breathing.lower() == 'yes' else 0
    ])
    
    if vomiting == 'yes' and diarrhea == 'yes':
        return 'Gastroenteritis'
    elif coughing == 'yes' and labored_breathing == 'yes':
        return 'Upper Respiratory Infection'
    elif appetite_loss == 'yes' and vomiting == 'yes':
        return 'Digestive Disorder'
    elif diarrhea == 'yes':
        return 'Intestinal Disorder'
    elif coughing == 'yes':
        return 'Respiratory Condition'
    elif labored_breathing == 'yes':
        return 'Respiratory Distress'
    elif symptoms_count >= 3:
        return 'Systemic Illness'
    else:
        return 'General Illness'

if __name__ == '__main__':
    app.run(debug=True, port=5000)
