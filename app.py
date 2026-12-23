from flask import Flask, render_template, request, redirect, session, url_for
import sqlite3
import os
from datetime import date
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'voterproject'

UPLOAD_FOLDER = os.path.join('static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# DATABASE CONNECTION
def connect_db():
    conn = sqlite3.connect('voters.db')
    conn.row_factory = sqlite3.Row
    return conn


def get_election_settings():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM election_config")
    rows = cursor.fetchall()
    conn.close()
    return {row['key']: row['value'] for row in rows}


def get_voting_status():
    settings = get_election_settings()
    session_status = settings.get('voting_session_status', 'closed')
    date_str = settings.get('voting_date', '2026-07-15')
    election_title = settings.get('election_title', 'General Assembly Elections 2026')
    
    try:
        voting_date = date.fromisoformat(date_str)
    except ValueError:
        voting_date = date(2026, 7, 15)

    if session_status == 'open':
        status = 'open'
        message = 'Voting is open today.'
    else:
        status = 'closed'
        message = 'Voting is closed by the administrator.'

    return {
        'status': status,
        'message': message,
        'date': voting_date.strftime('%d %B %Y'),
        'date_raw': date_str,
        'title': election_title,
        'session_status': session_status
    }


# CREATE TABLE
def create_table():
    conn = connect_db()

    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT UNIQUE,
            password TEXT,
            age INTEGER,
            ward TEXT,
            role TEXT,
            photo_path TEXT DEFAULT 'images/voter-photo.jpg'
        )
    ''')

    columns = [
        column['name']
        for column in conn.execute('PRAGMA table_info(users)').fetchall()
    ]

    if 'age' not in columns:
        conn.execute('ALTER TABLE users ADD COLUMN age INTEGER')

    if 'ward' not in columns:
        conn.execute('ALTER TABLE users ADD COLUMN ward TEXT')
        
    if 'photo_path' not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN photo_path TEXT DEFAULT 'images/voter-photo.jpg'")

    if 'voter_id' not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN voter_id TEXT")
        conn.commit()
        conn.execute("UPDATE users SET voter_id = 'ECI-205-1-' || id WHERE voter_id IS NULL OR voter_id = ''")

    conn.execute('''
        CREATE TABLE IF NOT EXISTS votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE,
            candidate_id TEXT,
            candidate_name TEXT
        )
    ''')

    conn.execute('''
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            party TEXT,
            symbol TEXT
        )
    ''')

    conn.execute('''
        CREATE TABLE IF NOT EXISTS polling_booths (
            ward TEXT PRIMARY KEY,
            name TEXT,
            address TEXT
        )
    ''')

    conn.execute('''
        CREATE TABLE IF NOT EXISTS election_config (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    ''')

    # Seed candidates if empty
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as count FROM candidates")
    if cursor.fetchone()["count"] == 0:
        initial_candidates = [
            ("Asha K", "People Welfare Party", "images/symbol_peoples_welfare.png"),
            ("Ramesh P", "Development Party", "images/symbol_development.png"),
            ("Suresh Kumar", "Independent", "images/symbol_independent.png")
        ]
        cursor.executemany(
            "INSERT INTO candidates (name, party, symbol) VALUES (?, ?, ?)",
            initial_candidates
        )

    # Seed polling booths if empty
    cursor.execute("SELECT COUNT(*) as count FROM polling_booths")
    if cursor.fetchone()["count"] == 0:
        initial_booths = [
            ("Puttur Town", "Town Hall Puttur", "Near Bus Stand, Puttur, Dakshina Kannada, Karnataka"),
            ("Bolwar", "Govt PU College", "Bolwar, Puttur, Dakshina Kannada, Karnataka"),
            ("Kabaka", "Govt Higher Primary School Kabaka", "Kabaka, Puttur, Dakshina Kannada, Karnataka"),
            ("Nelyadi", "Community Hall Nelyadi", "Nelyadi, Puttur Taluk, Dakshina Kannada, Karnataka"),
            ("Darbe", "Govt High School Darbe", "Darbe, Puttur, Dakshina Kannada, Karnataka")
        ]
        cursor.executemany(
            "INSERT INTO polling_booths (ward, name, address) VALUES (?, ?, ?)",
            initial_booths
        )

    # Seed settings if empty
    cursor.execute("SELECT COUNT(*) as count FROM election_config")
    if cursor.fetchone()["count"] == 0:
        cursor.executemany(
            "INSERT INTO election_config (key, value) VALUES (?, ?)",
            [
                ("voting_date", "2026-07-15"),
                ("election_title", "General Assembly Elections 2026"),
                ("voting_session_status", "closed")
            ]
        )

    conn.commit()
    conn.close()


create_table()


# HOME PAGE
@app.route('/')
def home():
    return render_template('index.html', voting_status=get_voting_status())


# REGISTER PAGE
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        voter_id = request.form['voter_id'].strip().upper()
        password = request.form['password']
        age = int(request.form['age'])
        ward = request.form['ward']
        role = 'user'

        if age < 18:
            return render_template(
                'register.html',
                error='Not eligible. Age must be 18 or above to register.',
                name=name,
                email=email,
                voter_id=voter_id,
                age=age,
                ward=ward
            )

        conn = connect_db()
        
        # Check if voter ID already exists
        existing_voter_id = conn.execute('SELECT * FROM users WHERE voter_id=?', (voter_id,)).fetchone()
        if existing_voter_id:
            conn.close()
            return render_template(
                'register.html',
                error='Voter ID is already registered. Please check or login.',
                name=name,
                email=email,
                voter_id=voter_id,
                age=age,
                ward=ward
            )

        # Check if email already exists
        existing_user = conn.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
        if existing_user:
            conn.close()
            return render_template(
                'register.html',
                error='Email is already registered. Please login.',
                name=name,
                email=email,
                voter_id=voter_id,
                age=age,
                ward=ward
            )

        # Hash the password
        hashed_password = generate_password_hash(password)

        # Profile Photo Upload
        photo_path = 'images/voter-photo.jpg'
        photo_file = request.files.get('photo')
        if photo_file and photo_file.filename != '':
            filename = secure_filename(photo_file.filename)
            unique_filename = f"{email.replace('@', '_').replace('.', '_')}_{filename}"
            save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
            photo_file.save(save_path)
            photo_path = f"uploads/{unique_filename}"

        conn.execute(
            'INSERT INTO users (name, email, password, age, ward, role, photo_path, voter_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
            (name, email, hashed_password, age, ward, role, photo_path, voter_id)
        )

        conn.commit()
        conn.close()

        return redirect('/login')

    return render_template('register.html')


# LOGIN PAGE
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = connect_db()
        user = conn.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
        conn.close()

        if user:
            # Check hashed password, with fallback to plain text for old seeded records
            if user['password'].startswith(('pbkdf2:', 'scrypt:', 'bcrypt:', 'argon2:')):
                is_valid = check_password_hash(user['password'], password)
            else:
                is_valid = (user['password'] == password)

            if is_valid:
                session['user_id'] = user['id']
                session['user'] = user['name']
                session['role'] = user['role']

                if user['role'] == 'admin':
                    return redirect('/admin')
                else:
                    return redirect('/dashboard')
            else:
                return render_template('login.html', error="Invalid Email or Password")
        else:
            return render_template('login.html', error="Invalid Email or Password")

    return render_template('login.html')


# USER DASHBOARD
@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')

    conn = connect_db()
    
    if request.method == 'POST':
        # Handle profile picture upload from dashboard
        photo_file = request.files.get('photo')
        if photo_file and photo_file.filename != '':
            user = conn.execute('SELECT email FROM users WHERE id=?', (session['user_id'],)).fetchone()
            if user:
                filename = secure_filename(photo_file.filename)
                unique_filename = f"{user['email'].replace('@', '_').replace('.', '_')}_{filename}"
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                photo_file.save(save_path)
                photo_path = f"uploads/{unique_filename}"
                
                conn.execute('UPDATE users SET photo_path=? WHERE id=?', (photo_path, session['user_id']))
                conn.commit()

    user = conn.execute('SELECT * FROM users WHERE id=?', (session['user_id'],)).fetchone()
    
    # Check if user voted
    vote = conn.execute('SELECT * FROM votes WHERE user_id=?', (session['user_id'],)).fetchone()
    conn.close()

    if user:
        return render_template('dashboard.html', user=user, vote=vote, voting_status=get_voting_status())

    return redirect('/login')


# REGISTRATION SLIP PAGE
@app.route('/slip')
def slip():
    if 'user_id' in session:
        conn = connect_db()

        user = conn.execute(
            'SELECT * FROM users WHERE id=?',
            (session['user_id'],)
        ).fetchone()

        if user:
            ward = user['ward'] or 'Puttur Town'
            
            # Fetch dynamic Polling Booth from database mapping
            booth = conn.execute(
                'SELECT * FROM polling_booths WHERE ward = ?',
                (ward,)
            ).fetchone()
            
            if not booth:
                booth = {
                    'name': 'Town Hall Puttur',
                    'address': 'Near Bus Stand, Puttur, Dakshina Kannada, Karnataka'
                }
                
            vote = conn.execute(
                'SELECT * FROM votes WHERE user_id=?',
                (user['id'],)
            ).fetchone()

            conn.close()

            return render_template(
                'slip.html',
                user=user,
                booth=booth,
                vote=vote,
                voting_status=get_voting_status()
            )

        conn.close()

    return redirect('/login')


# ONLINE VOTING PAGE
@app.route('/voting')
def voting():
    if 'user_id' not in session:
        return redirect('/login')

    conn = connect_db()

    user = conn.execute(
        'SELECT * FROM users WHERE id=?',
        (session['user_id'],)
    ).fetchone()

    vote = conn.execute(
        'SELECT * FROM votes WHERE user_id=?',
        (session['user_id'],)
    ).fetchone()

    candidates = conn.execute('SELECT * FROM candidates').fetchall()
    conn.close()

    return render_template(
        'voting.html',
        user=user,
        candidates=candidates,
        vote=vote,
        voting_status=get_voting_status()
    )


# ONLINE VOTING
@app.route('/vote', methods=['POST'])
def vote():
    if 'user_id' not in session:
        return redirect('/login')

    status = get_voting_status()
    if status['status'] != 'open':
        return redirect('/voting')

    candidate_id = request.form['candidate_id']

    conn = connect_db()
    
    # Fetch candidate
    candidate = conn.execute('SELECT * FROM candidates WHERE id=?', (candidate_id,)).fetchone()

    if not candidate:
        conn.close()
        return redirect('/dashboard')

    existing_vote = conn.execute(
        'SELECT * FROM votes WHERE user_id=?',
        (session['user_id'],)
    ).fetchone()

    if not existing_vote:
        conn.execute(
            'INSERT INTO votes (user_id, candidate_id, candidate_name) VALUES (?, ?, ?)',
            (
                session['user_id'],
                str(candidate['id']),
                candidate['name']
            )
        )
        conn.commit()

    conn.close()

    return redirect('/voting')


# ADMIN PANEL
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if 'user' not in session or session['role'] != 'admin':
        return redirect('/login')

    conn = connect_db()

    if request.method == 'POST':
        action = request.form.get('action')
        
        # Action: Update settings (election date/title)
        if action == 'update_settings':
            voting_date = request.form.get('voting_date')
            election_title = request.form.get('election_title')
            conn.execute("INSERT OR REPLACE INTO election_config (key, value) VALUES ('voting_date', ?)", (voting_date,))
            conn.execute("INSERT OR REPLACE INTO election_config (key, value) VALUES ('election_title', ?)", (election_title,))
            conn.commit()
            
        # Action: Start voting session
        elif action == 'start_voting':
            conn.execute("INSERT OR REPLACE INTO election_config (key, value) VALUES ('voting_session_status', 'open')")
            conn.commit()
            
        # Action: Stop voting session
        elif action == 'stop_voting':
            conn.execute("INSERT OR REPLACE INTO election_config (key, value) VALUES ('voting_session_status', 'closed')")
            conn.commit()
            
        # Action: Reset election (wipe votes)
        elif action == 'reset_election':
            conn.execute("DELETE FROM votes")
            conn.commit()
            
        # Action: Add candidate
        elif action == 'add_candidate':
            name = request.form.get('name')
            party = request.form.get('party')
            symbol = 'images/symbol_independent.png'
            symbol_file = request.files.get('symbol_file')
            if symbol_file and symbol_file.filename != '':
                filename = secure_filename(symbol_file.filename)
                symbol_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                symbol_file.save(symbol_path)
                symbol = f"uploads/{filename}"
            
            try:
                conn.execute("INSERT INTO candidates (name, party, symbol) VALUES (?, ?, ?)", (name, party, symbol))
                conn.commit()
            except sqlite3.IntegrityError:
                pass
                
        # Action: Delete candidate
        elif action == 'delete_candidate':
            candidate_id = request.form.get('candidate_id')
            conn.execute("DELETE FROM candidates WHERE id=?", (candidate_id,))
            conn.commit()
            
        # Action: Update Polling Booth Station / Address
        elif action == 'update_booth':
            ward = request.form.get('ward')
            name = request.form.get('name')
            address = request.form.get('address')
            conn.execute("INSERT OR REPLACE INTO polling_booths (ward, name, address) VALUES (?, ?, ?)", (ward, name, address))
            conn.commit()
            
        # Action: Delete registered voter
        elif action == 'delete_user':
            user_id = request.form.get('user_id')
            conn.execute("DELETE FROM users WHERE id=?", (user_id,))
            conn.execute("DELETE FROM votes WHERE user_id=?", (user_id,))
            conn.commit()

    # Retrieve all users (excluding admins to prevent self-deletion)
    users = conn.execute("SELECT * FROM users WHERE role != 'admin'").fetchall()

    # Retrieve all polling booths
    booths = conn.execute("SELECT * FROM polling_booths").fetchall()

    # Calculate statistics
    # 1. Total registered voters
    total_voters = conn.execute("SELECT COUNT(*) as count FROM users WHERE role = 'user'").fetchone()['count']
    
    # 2. Total votes cast
    total_votes = conn.execute("SELECT COUNT(*) as count FROM votes").fetchone()['count']
    
    # 3. Turnout percentage
    turnout = round((total_votes / total_voters * 100), 2) if total_voters > 0 else 0

    # 4. Candidate vote results
    candidates = conn.execute("SELECT * FROM candidates").fetchall()
    
    # Map vote counts to candidate IDs
    vote_counts_raw = conn.execute("SELECT candidate_id, COUNT(*) as count FROM votes GROUP BY candidate_id").fetchall()
    vote_counts = {str(item['candidate_id']): item['count'] for item in vote_counts_raw}
    
    vote_results = []
    for candidate in candidates:
        cid_str = str(candidate['id'])
        # Account for older legacy entries that stored "candidate_1" or "candidate_2"
        count = vote_counts.get(cid_str, 0)
        if cid_str == '1':
            count += vote_counts.get('candidate_1', 0)
        elif cid_str == '2':
            count += vote_counts.get('candidate_2', 0)
            
        vote_results.append({
            'id': candidate['id'],
            'name': candidate['name'],
            'party': candidate['party'],
            'symbol': candidate['symbol'],
            'total_votes': count
        })

    # 5. Ward stats
    ward_stats = conn.execute('''
        SELECT ward, COUNT(*) as count 
        FROM users 
        WHERE role = 'user' 
        GROUP BY ward
    ''').fetchall()

    conn.close()

    return render_template(
        'admin.html',
        users=users,
        booths=booths,
        vote_results=vote_results,
        total_votes=total_votes,
        total_voters=total_voters,
        turnout=turnout,
        ward_stats=ward_stats,
        voting_status=get_voting_status()
    )


# AWARENESS PAGE
@app.route('/awareness')
def awareness():
    return render_template('awareness.html')


# LOGOUT
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


# RUN APPLICATION
if __name__ == '__main__':
    app.run(debug=True)
