from flask import Flask, jsonify, request, render_template
from flask_cors import CORS 
from functools import wraps 
import uuid
import json # Import json for persistence
import os # Import os for file path checking

app = Flask(__name__)
CORS(app) 

DATA_FILE = 'cms_data.json'

# --- 1. SIMULATED DATABASE (Persistent) ---

def generate_id(prefix='item'):
    """Generates a unique, short ID for simulation."""
    return f"{prefix}-{str(uuid.uuid4())[:8]}"

# Initial structure used only if cms_data.json does not exist
INITIAL_DATA = {
    'staff': [
        {'id': generate_id('stf'), 'name': "Rev. Fr. Lakmin Silva", 'position': "Rector", 'subject': "Leadership & Theology", 'bio': "Guiding our college with a vision focused on faith, knowledge, virtue, and service...", 'img': "https://placehold.co/150x150/0A1F44/FFB800?text=Rector"},
        {'id': generate_id('stf'), 'name': "Mrs. Nimali Fernando", 'position': "Head of Primary Section", 'subject': "English Medium", 'bio': "With over 15 years of experience, Mrs. Fernando is dedicated to shaping young minds...", 'img': "https://placehold.co/150x150/D1D5DB/1F2937?text=Teacher+A"},
        {'id': generate_id('stf'), 'name': "Mr. Suman Ratnayake", 'position': "A/L Commerce Coordinator", 'subject': "Accounting & Business Studies", 'bio': "Mr. Ratnayake drives excellence in the Commerce stream...", 'img': "https://placehold.co/150x150/9CA3AF/111827?text=Teacher+B"},
    ],
    'sports': [
        {'id': 'cricket', 'name': "Cricket", 'emoji': "🏏", 'coach': "Mr. Rohan Siriwardena", 'description': "Cricket is our flagship sport, fostering discipline and competitive spirit.", 'img': "https://placehold.co/600x400/27ae60/ffffff?text=Cricket+Team"},
        {'id': 'basketball', 'name': "Basketball", 'emoji': "🏀", 'coach': "Mrs. Anjali Premathilake", 'description': "The basketball program promotes teamwork, speed, and strategic thinking on the court.", 'img': "https://placehold.co/600x400/e67e22/ffffff?text=Basketball+Game"},
    ],
    'associations': [
        {'id': 'media', 'name': "Media Unit", 'emoji': "🎥", 'patron': "Mrs. Shanika Ranasinghe", 'focus': "College Journalism, Photography & Video Production", 'description': "The Media Unit is responsible for documenting all college events...", 'img': "https://placehold.co/600x400/9b59b6/ffffff?text=Media+Unit"},
        {'id': 'it', 'name': "IT Club", 'emoji': "💻", 'patron': "Mr. Harsha Liyanage", 'focus': "Coding competitions, hardware assembly, and digital literacy", 'description': "Fostering the next generation of tech innovators.", 'img': "https://placehold.co/600x400/4B77BE/FFFFFF?text=IT+Club"},
    ],
    'gallery': [
        {'id': generate_id('img'), 'title': "Kite Festival", 'category': "school", 'main_src': "https://placehold.co/600x400/F4D03F/0A1F44?text=Kite+Festival", 'date': "2023-04", 'related_id': None, 'additional_srcs': [], 'nrrd_src': None, 'is_latest': True},
        {'id': generate_id('img'), 'title': "Sports Meet Opening", 'category': "sports", 'main_src': "https://placehold.co/600x400/F4D03F/0A1F44?text=Sports+Meet", 'date': "2024-02", 'related_id': None, 'additional_srcs': ['https://placehold.co/300x200/F4D03F/0A1F44?text=Photo+2', 'https://placehold.co/300x200/F4D03F/0A1F44?text=Photo+3'], 'nrrd_src': 'https://mock-storage.com/nrrd/scan-data.nrrd', 'is_latest': True},
        {'id': generate_id('img'), 'title': "Cricket Team Photo", 'category': "sports", 'main_src': "https://placehold.co/600x400/F4D03F/0A1F44?text=CRICKET+VICTORY", 'date': "2024-05", 'related_id': "cricket", 'additional_srcs': [], 'nrrd_src': None, 'is_latest': False},
        {'id': generate_id('img'), 'title': "IT Club Workshop", 'category': "associations", 'main_src': "https://placehold.co/600x400/4B77BE/FFFFFF?text=IT+CLUB+CODING", 'date': "2024-03", 'related_id': "it", 'additional_srcs': [], 'nrrd_src': None, 'is_latest': False},
    ],
}

def load_db():
    """Loads DB from JSON file, or creates file with initial data if not found."""
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} corrupted. Resetting data.")
            save_db(INITIAL_DATA)
            return INITIAL_DATA
    else:
        print(f"Info: {DATA_FILE} not found. Initializing new data file.")
        save_db(INITIAL_DATA)
        return INITIAL_DATA

def save_db(data):
    """Saves the current database state to the JSON file."""
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=4)

# Initialize the live database dictionary on startup
DB = load_db()

# --- 2. USER MANAGEMENT (In-memory) ---
USERS = {
    'rector': 'joseph1953',
    'admin': 'prefect@sjc',
    'media': 'media123',
    'sports': 'sports123'
}
ACTIVE_SESSIONS = {} 

# --- 3. SERVING HTML FILES ---
@app.route('/')
def serve_index():
    """Serves the main public website."""
    return render_template('index.html')

@app.route('/admin')
def serve_admin():
    """Serves the admin panel template."""
    return render_template('admin.html')

# --- 4. AUTHENTICATION DECORATOR AND ROUTES ---

def token_required(f):
    """Decorator to enforce authentication via X-Access-Token header."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('X-Access-Token')
        if not token or token not in ACTIVE_SESSIONS:
            return jsonify({'message': 'Authentication Token is missing or invalid.'}), 401
        return f(*args, **kwargs)
    return decorated

@app.route('/api/login', methods=['POST'])
def login_user():
    """Handles user login, validates credentials, and issues an access token."""
    auth = request.json
    if not auth or not auth.get('username') or not auth.get('password'):
        return jsonify({'message': 'Credentials missing in request body'}), 400

    username = auth.get('username')
    password = auth.get('password')

    if username in USERS and USERS[username] == password:
        token = str(uuid.uuid4())
        ACTIVE_SESSIONS[token] = username
        return jsonify({'token': token, 'username': username}), 200

    return jsonify({'message': 'Invalid Username or Password'}), 401

@app.route('/api/logout', methods=['POST'])
@token_required
def logout_user():
    """Removes the session token from active sessions."""
    token = request.headers.get('X-Access-Token')
    if token in ACTIVE_SESSIONS:
        del ACTIVE_SESSIONS[token]
        return jsonify({'message': 'Successfully logged out'}), 200
    return jsonify({'message': 'Token already logged out or invalid'}), 200


# --- 5. PUBLIC API ENDPOINTS (GET - Read Operations for Frontend) ---

@app.route('/api/data')
def get_all_data():
    """Returns all data necessary for the front-end to render the home page and dynamic lists."""
    return jsonify(DB)

@app.route('/api/<item_type>/<item_id>')
def get_single_item(item_type, item_id):
    """Returns a single item by type and ID."""
    if item_type not in DB:
        return jsonify({"error": "Invalid item type"}), 404
    
    item = next((i for i in DB[item_type] if i['id'] == item_id), None)
    
    if item:
        return jsonify(item)
    return jsonify({"error": f"{item_type.capitalize()} not found"}), 404

# --- 6. ADMIN CRUD ENDPOINTS (PROTECTED) ---

@app.route('/api/upload', methods=['POST'])
@token_required 
def upload_file():
    """
    Simulates saving actual file content (Base64 string) to the server 
    and returns the public static URL that the frontend should use.
    """
    uploaded_files_data = request.json.get('files', [])
    uploaded_urls = []
    
    for file_data in uploaded_files_data:
        filename = file_data.get('name', 'file')
        mimetype = file_data.get('mimetype', 'image/jpeg')
        # content_b64 is received but we don't save the raw file in this simulation
        
        # --- SIMULATION ONLY ---
        unique_id = generate_id('up')
        if 'image' in mimetype:
            # Note: We return a relative path for Flask to serve
            mock_url = f"/static/uploads/img_{unique_id}.jpg"
        elif 'nrrd' in mimetype:
             mock_url = f"https://sjc-storage.com/nrrd/file_{unique_id}.nrrd"
        else:
             mock_url = f"/static/uploads/file_{unique_id}"

        uploaded_urls.append({'name': filename, 'url': mock_url, 'mimetype': mimetype})
        
    return jsonify({'message': f'Simulated successful upload of {len(uploaded_urls)} files.', 'urls': uploaded_urls}), 200


@app.route('/api/<item_type>', methods=['POST'])
@token_required 
def create_item(item_type):
    """Adds a new item to a collection (Sport, Association, Gallery, Staff)."""
    global DB 
    
    # Check if item_type is valid (now allows all types)
    if item_type not in DB:
        return jsonify({"error": "Invalid item type"}), 400
    
    data = request.json
    data['id'] = generate_id(item_type[:3]) 
    
    if item_type == 'gallery':
        data['additional_srcs'] = data.get('additional_srcs', [])
        data['nrrd_src'] = data.get('nrrd_src', None)
        data['is_latest'] = data.get('is_latest') == 'true'

    DB[item_type].append(data)
    save_db(DB) # Save changes after creation
    return jsonify(data), 201

@app.route('/api/<item_type>/<item_id>', methods=['PUT'])
@token_required 
def update_item(item_type, item_id):
    """Updates an existing item."""
    global DB 

    # Check if item_type is valid (now allows all types)
    if item_type not in DB:
        return jsonify({"error": "Invalid item type"}), 400
    
    data = request.json
    
    if item_type == 'gallery':
        if 'is_latest' in data:
            data['is_latest'] = data['is_latest'] == 'true'
        
    for i, item in enumerate(DB[item_type]):
        if item['id'] == item_id:
            DB[item_type][i] = {**item, **data}
            save_db(DB) # Save changes after update
            return jsonify(DB[item_type][i]), 200
            
    return jsonify({"error": f"{item_type.capitalize()} not found"}), 404

@app.route('/api/<item_type>/<item_id>', methods=['DELETE'])
@token_required 
def delete_item(item_type, item_id):
    """Deletes an item."""
    global DB 
    
    # FIX: The restriction for 'staff' deletion has been removed.
    if item_type not in DB:
        return jsonify({"error": "Invalid item type"}), 400
        
    initial_length = len(DB[item_type])
    DB[item_type] = [item for item in DB[item_type] if item['id'] != item_id]
    
    if len(DB[item_type]) < initial_length:
        save_db(DB) # Save changes after deletion
        return jsonify({"success": True}), 200
    return jsonify({"error": f"{item_type.capitalize()} not found"}), 404


if __name__ == '__main__':
    print("\n\n--- Starting Flask CMS Backend ---")
    print("API Endpoints are active and protected.")
    print("Public Site: http://127.0.0.1:5000/")
    print("Admin Panel: http://127.0.0.1:5000/admin")
    print("Available Users: rector, admin, media, sports (Password: check USERS dict)")
    app.run(debug=True)
