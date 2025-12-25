from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import mysql.connector
from mysql.connector import pooling
import random, smtplib, ssl
from email.message import EmailMessage
import bcrypt
from datetime import datetime, timedelta

app = Flask(__name__)
CORS(app)

# MySQL connection pool
dbconfig = {
    "host": "localhost",
    "user": "root",
    "password": "",  # XAMPP MySQL password
    "database": "email_verification"
}
cnxpool = pooling.MySQLConnectionPool(pool_name="mypool", pool_size=10, **dbconfig)

# Gmail credentials
GMAIL_USER = "maithilkorat2006@gmail.com"  # Replace with your email
GMAIL_APP_PW = "rnnshsekbblmovma"   # Replace with your app password

def get_db_connection():
    """Get database connection from pool"""
    return cnxpool.get_connection()

def send_email(to_email, otp, purpose='registration'):
    """Send OTP email"""
    msg = EmailMessage()
    
    if purpose == 'registration':
        msg['Subject'] = "Email Verification - Registration"
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: 'Poppins', Arial, sans-serif; background-color: #f4f4f4; margin: 0; padding: 0; }}
                .container {{ max-width: 600px; margin: 50px auto; background: #ffffff; border-radius: 10px; box-shadow: 0 0 20px rgba(0, 0, 0, 0.1); overflow: hidden; }}
                .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; text-align: center; color: white; }}
                .header h1 {{ margin: 0; font-size: 28px; }}
                .content {{ padding: 40px 30px; text-align: center; }}
                .code-box {{ background: #f8f9fa; border: 2px dashed #7494ec; border-radius: 10px; padding: 20px; margin: 30px 0; font-size: 36px; font-weight: bold; color: #7494ec; letter-spacing: 8px; }}
                .message {{ color: #666; font-size: 16px; line-height: 1.6; margin: 20px 0; }}
                .warning {{ background: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; margin: 20px 0; text-align: left; color: #856404; font-size: 14px; }}
                .footer {{ background: #f8f9fa; padding: 20px; text-align: center; color: #999; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🔐 Email Verification</h1>
                </div>
                <div class="content">
                    <p class="message">Thank you for registering! Please use the verification code below:</p>
                    <div class="code-box">{otp}</div>
                    <p class="message">This code will expire in <strong>10 minutes</strong>.</p>
                    <div class="warning">⚠️ <strong>Security Note:</strong> Never share this code with anyone.</div>
                </div>
                <div class="footer">
                    <p>&copy; 2025 Your Company. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
    else:  # reset password
        msg['Subject'] = "Password Reset Verification Code"
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: 'Poppins', Arial, sans-serif; background-color: #f4f4f4; margin: 0; padding: 0; }}
                .container {{ max-width: 600px; margin: 50px auto; background: #ffffff; border-radius: 10px; box-shadow: 0 0 20px rgba(0, 0, 0, 0.1); overflow: hidden; }}
                .header {{ background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); padding: 30px; text-align: center; color: white; }}
                .header h1 {{ margin: 0; font-size: 28px; }}
                .content {{ padding: 40px 30px; text-align: center; }}
                .code-box {{ background: #f8f9fa; border: 2px dashed #f5576c; border-radius: 10px; padding: 20px; margin: 30px 0; font-size: 36px; font-weight: bold; color: #f5576c; letter-spacing: 8px; }}
                .message {{ color: #666; font-size: 16px; line-height: 1.6; margin: 20px 0; }}
                .warning {{ background: #ffebee; border-left: 4px solid #f44336; padding: 15px; margin: 20px 0; text-align: left; color: #c62828; font-size: 14px; }}
                .footer {{ background: #f8f9fa; padding: 20px; text-align: center; color: #999; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🔑 Password Reset</h1>
                </div>
                <div class="content">
                    <p class="message">We received a request to reset your password. Use the code below:</p>
                    <div class="code-box">{otp}</div>
                    <p class="message">This code will expire in <strong>10 minutes</strong>.</p>
                    <div class="warning">⚠️ <strong>Important:</strong> If you didn't request this, please ignore this email.</div>
                </div>
                <div class="footer">
                    <p>&copy; 2025 Your Company. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
    
    msg['From'] = GMAIL_USER
    msg['To'] = to_email
    msg.add_alternative(html_content, subtype='html')

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
            server.login(GMAIL_USER, GMAIL_APP_PW)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/send-verification-code", methods=["POST"])
def send_verification_code():
    """Send OTP for registration"""
    data = request.get_json()
    email = data.get("email")
    
    if not email:
        return jsonify({"success": False, "message": "Email required"}), 400

    otp = str(random.randint(100000, 999999))

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Delete old OTPs for this email
        cursor.execute("DELETE FROM otp_data WHERE email=%s AND purpose='registration'", (email,))
        
        # Insert new OTP
        cursor.execute(
            "INSERT INTO otp_data (email, otp, purpose) VALUES (%s, %s, 'registration')", 
            (email, otp)
        )
        conn.commit()
        cursor.close()
        conn.close()

        # Send email
        if send_email(email, otp, 'registration'):
            return jsonify({"success": True, "message": "Verification code sent successfully!"})
        else:
            return jsonify({"success": False, "message": "Failed to send email"}), 500
            
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/verify-code", methods=["POST"])
def verify_code():
    """Verify OTP"""
    data = request.get_json()
    email = data.get("email")
    otp = data.get("code")
    purpose = data.get("purpose", "registration")

    if not email or not otp:
        return jsonify({"success": False, "message": "Email and code required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Get the latest OTP (within last 10 minutes)
        cursor.execute(
            """SELECT * FROM otp_data 
               WHERE email=%s AND purpose=%s 
               AND created_at > DATE_SUB(NOW(), INTERVAL 10 MINUTE)
               ORDER BY created_at DESC LIMIT 1""", 
            (email, purpose)
        )
        record = cursor.fetchone()
        
        if record and record["otp"] == otp:
            # Delete used OTP
            cursor.execute("DELETE FROM otp_data WHERE id=%s", (record['id'],))
            conn.commit()
            cursor.close()
            conn.close()
            return jsonify({"success": True, "message": "Verification successful"})
        else:
            cursor.close()
            conn.close()
            return jsonify({"success": False, "message": "Invalid or expired code"}), 400
            
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/register", methods=["POST"])
def register():
    """Complete registration and save user"""
    data = request.get_json()
    
    # Extract data
    full_name = data.get("fullName")
    phone = data.get("phone")
    user_type = data.get("userType")
    email = data.get("email")
    password = data.get("password")
    
    # Optional student data
    student_type = data.get("studentType")
    education_level = data.get("educationLevel")
    stream = data.get("stream")
    branch = data.get("branch")
    institute_name = data.get("instituteName")

    if not all([full_name, phone, user_type, email, password]):
        return jsonify({"success": False, "message": "All required fields must be filled"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if email already exists
        cursor.execute("SELECT id FROM student WHERE email=%s", (email,))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({"success": False, "message": "Email already registered"}), 400
        
        # Hash password
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        # Insert user
        cursor.execute(
            """INSERT INTO student 
               (full_name, phone, user_type, student_type, education_level, 
                stream, branch, institute_name, email, password, is_verified) 
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1)""",
            (full_name, phone, user_type, student_type, education_level, 
             stream, branch, institute_name, email, hashed_password)
        )
        
        conn.commit()
        user_id = cursor.lastrowid
        cursor.close()
        conn.close()
        
        return jsonify({
            "success": True, 
            "message": "Registration successful!",
            "userId": user_id
        })
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/login", methods=["POST"])
def login():
    """User login"""
    data = request.get_json()
    email_or_phone = data.get("emailOrPhone")
    password = data.get("password")

    if not email_or_phone or not password:
        return jsonify({"success": False, "message": "Email/Phone and password required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Check if input is email or phone
        if '@' in email_or_phone:
            cursor.execute("SELECT * FROM student WHERE email=%s", (email_or_phone,))
        else:
            cursor.execute("SELECT * FROM student WHERE phone=%s", (email_or_phone,))
        
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if user and bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('utf-8')):
            # Remove password from response
            user.pop('password', None)
            return jsonify({
                "success": True, 
                "message": "Login successful!",
                "user": user
            })
        else:
            return jsonify({"success": False, "message": "Invalid credentials"}), 401
            
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/send-reset-code", methods=["POST"])
def send_reset_code():
    """Send OTP for password reset"""
    data = request.get_json()
    email = data.get("email")
    
    if not email:
        return jsonify({"success": False, "message": "Email required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if email exists
        cursor.execute("SELECT id FROM student WHERE email=%s", (email,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({"success": False, "message": "Email not found"}), 404
        
        otp = str(random.randint(100000, 999999))
        
        # Delete old OTPs
        cursor.execute("DELETE FROM otp_data WHERE email=%s AND purpose='reset'", (email,))
        
        # Insert new OTP
        cursor.execute(
            "INSERT INTO otp_data (email, otp, purpose) VALUES (%s, %s, 'reset')", 
            (email, otp)
        )
        conn.commit()
        cursor.close()
        conn.close()

        # Send email
        if send_email(email, otp, 'reset'):
            return jsonify({"success": True, "message": "Reset code sent successfully!"})
        else:
            return jsonify({"success": False, "message": "Failed to send email"}), 500
            
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/reset-password", methods=["POST"])
def reset_password():
    """Reset password after verification"""
    data = request.get_json()
    email = data.get("email")
    new_password = data.get("password")

    if not email or not new_password:
        return jsonify({"success": False, "message": "Email and password required"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Hash new password
        hashed_password = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
        
        # Update password
        cursor.execute(
            "UPDATE student SET password=%s WHERE email=%s", 
            (hashed_password, email)
        )
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "message": "Password reset successfully!"})
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/google-login", methods=["POST"])
def google_login():
    """Handle Google login"""
    data = request.get_json()
    email = data.get("email")
    name = data.get("name")
    google_id = data.get("googleId")
    
    if not email or not google_id:
        return jsonify({"success": False, "message": "Email and Google ID required"}), 400
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Check if user exists
        cursor.execute("SELECT * FROM student WHERE email=%s", (email,))
        user = cursor.fetchone()
        
        if user:
            # Update google_id if not set
            if not user['google_id']:
                cursor.execute("UPDATE student SET google_id=%s WHERE email=%s", (google_id, email))
                conn.commit()
            
            user.pop('password', None)
            cursor.close()
            conn.close()
            return jsonify({"success": True, "message": "Login successful!", "user": user})
        else:
            # Create new user with Google account
            cursor.execute(
                """INSERT INTO student 
                   (full_name, email, google_id, user_type, phone, password, is_verified) 
                   VALUES (%s, %s, %s, 'student', '', '', 1)""",
                (name, email, google_id)
            )
            conn.commit()
            user_id = cursor.lastrowid
            cursor.close()
            conn.close()
            
            return jsonify({
                "success": True, 
                "message": "Account created and logged in!",
                "userId": user_id,
                "newUser": True
            })
            
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "ok", "message": "Server is running"}), 200

if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0', port=5000)