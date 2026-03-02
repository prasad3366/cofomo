from flask import Flask, request, jsonify
from flask_mysqldb import MySQL
from flask_cors import CORS
from config import Config
import smtplib
from email.message import EmailMessage
from flask import Response

app = Flask(__name__)
app.config.from_object(Config)
CORS(app)

mysql = MySQL(app)

ALLOWED_EXTENSIONS = {"pdf", "doc", "docx"} 


# ===================================
# Utility Functions
# ===================================

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ✅ HTML Wrapper (Cofomo Design)
def get_styled_email(content_body):
    return f"""
    <!DOCTYPE html>
    <html>
    <body style="margin:0; padding:0; background-color:#f4f6f9; font-family: Arial, sans-serif;">
        <table align="center" width="650" cellpadding="0" cellspacing="0"
            style="background:#ffffff; margin:30px auto; border-radius:8px; overflow:hidden; box-shadow:0 4px 12px rgba(0,0,0,0.08);">

            <!-- HEADER -->
            <tr>
                <td style="background: linear-gradient(90deg, #3b4cca, #5b6ee1); padding:20px 30px; color:#ffffff;">
                    <h2 style="margin:0;">Cofomo Tech</h2>
                    <p style="margin:5px 0 0 0; font-size:14px;">Excellence in Technology</p>
                </td>
            </tr>

            <!-- BODY -->
            <tr>
                <td style="padding:30px; color:#333333; font-size:14px; line-height:1.7;">
                    {content_body}
                </td>
            </tr>

            <!-- FOOTER -->
            <tr>
                <td style="background:#f1f3f6; padding:20px; text-align:center; font-size:12px; color:#666;">
                    <strong style="color:#3b4cca;">Cofomo Tech</strong><br><br>
                    This email and any attachments are confidential and intended solely for the addressee.
                    If you have received this email in error, please notify the sender immediately and delete it.<br><br>
                    © 2026 Cofomo Tech. All rights reserved.
                </td>
            </tr>

        </table>
    </body>
    </html>
    """


# ✅ Send Email (HTML + Text)
def send_email(subject, plain_body, recipient, html_body=None):
    try:
        msg = EmailMessage()
        msg["From"] = app.config["MAIL_USERNAME"]
        msg["To"] = recipient
        msg["Subject"] = subject

        # Plain fallback
        msg.set_content(plain_body)

        # HTML version
        if html_body:
            msg.add_alternative(html_body, subtype="html")

        with smtplib.SMTP(app.config["MAIL_SERVER"], app.config["MAIL_PORT"]) as server:
            server.starttls()
            server.login(app.config["MAIL_USERNAME"], app.config["MAIL_PASSWORD"])
            server.send_message(msg)

        return True
    except Exception as e:
        print("Email Error:", e)
        return False


# ===================================
# 1️⃣ CONTACT FORM
# ===================================

@app.route("/contact", methods=["POST"])
def contact():
    data = request.json

    if not data:
        return jsonify({"error": "Invalid JSON"}), 400

    full_name = data.get("full_name")
    email = data.get("email")
    phone = data.get("phone")
    service = data.get("service_interest")
    other_service_text = data.get("other_service_text")
    message = data.get("message")

    allowed_services = [
        "Consulting & Services",
        "Application Services & Solution",
        "Technologies & Platform",
        "Managed Services",
        "Professional Services",
        "Other"
    ]

    # ✅ Required field validation
    if not full_name or not email or not service or not message:
        return jsonify({"error": "Full name, email, service and message are required"}), 400

    # ✅ Service validation
    if service not in allowed_services:
        return jsonify({"error": "Invalid service selected"}), 400

    # ✅ If Other selected → require custom text
    if service == "Other":
        if not other_service_text:
            return jsonify({"error": "Please specify other service"}), 400
    else:
        other_service_text = None

    # Save to DB
    cur = mysql.connection.cursor()
    cur.execute("""
        INSERT INTO contact_messages 
        (full_name, email, phone, service_interest, other_service_text, message)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (full_name, email, phone, service, other_service_text, message))
    mysql.connection.commit()
    cur.close()

    # ---------------------------
    # 📩 Admin Email
    # ---------------------------
    service_display = service
    if service == "Other" and other_service_text:
        service_display = f"Other - {other_service_text}"

    admin_plain = f"""
New Contact Message:

Name: {full_name}
Email: {email}
Phone: {phone}
Service: {service_display}

Message:
{message}
"""

    send_email(
        "New Contact Message",
        admin_plain,
        app.config["MAIL_DEFAULT_RECEIVER"]
    )

    # ---------------------------
    # 📩 User Confirmation
    # ---------------------------
    user_plain = f"""
Hi {full_name},

Thank you for contacting us.

We have received your request regarding "{service_display}".
Our team will get back to you shortly.

Regards,
Cofomo Tech Team
"""

    user_html_body = f"""
    <p>Hi {full_name},</p>

    <p>Thank you for contacting us.</p>

    <p>We have received your request regarding 
    "<strong>{service_display}</strong>".<br>
    Our team will get back to you shortly.</p>

    <p>Regards,<br>
    Cofomo Tech Team</p>
    """

    styled_html = get_styled_email(user_html_body)

    send_email(
        "We Received Your Message",
        user_plain,
        email,
        styled_html
    )

    return jsonify({
        "message": "Contact message submitted successfully"
    }), 201

# ===================================
# 2️⃣ JOB APPLICATION
# ===================================

@app.route("/apply", methods=["POST"])
def apply():

    full_name = request.form.get("full_name")
    email = request.form.get("email")
    phone = request.form.get("phone")
    position = request.form.get("position")
    cover_letter = request.form.get("cover_letter")
    resume = request.files.get("resume")

    if not resume or not allowed_file(resume.filename):
        return jsonify({"error": "Only PDF, DOC, DOCX allowed"}), 400

    resume_data = resume.read()
    resume_filename = resume.filename
    resume_mimetype = resume.mimetype

    # Save in DB
    cur = mysql.connection.cursor()
    cur.execute("""
        INSERT INTO job_applications
        (full_name, email, phone, position, cover_letter,
         resume_filename, resume_mimetype, resume_data)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """, (
        full_name,
        email,
        phone,
        position,
        cover_letter,
        resume_filename,
        resume_mimetype,
        resume_data
    ))
    mysql.connection.commit()
    cur.close()

    # 📩 Admin Mail
    admin_plain = f"""
New Job Application:

Name: {full_name}
Email: {email}
Phone: {phone}
Position: {position}

Cover Letter:
{cover_letter}
"""

    send_email(
        f"New Application - {position}",
        admin_plain,
        app.config["MAIL_DEFAULT_RECEIVER"]
    )

    # 📩 Candidate Confirmation (Styled)
    user_plain = f"""
Hi {full_name},

Thank you for applying for the position of {position}.

We have successfully received your application.
Our HR team will review your profile and contact you soon.

Best Regards,
HR Team
"""

    user_html_body = f"""
    <p>Hi {full_name},</p>

    <p>Thank you for applying for the position of <strong>{position}</strong>.</p>

    <p>We have successfully received your application.<br>
    Our HR team will review your profile and contact you soon.</p>

    <p>Best Regards,<br>
    HR Team</p>
    """

    styled_html = get_styled_email(user_html_body)

    send_email(
        "Application Received Successfully",
        user_plain,
        email,
        styled_html
    )

    return jsonify({"message": "Application submitted successfully"}), 201




# ===================================
# 📥 GET Resume by Application ID
# ===================================

@app.route("/resume/<int:application_id>", methods=["GET"])
def get_resume(application_id):

    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT resume_filename, resume_mimetype, resume_data
        FROM job_applications
        WHERE id = %s
    """, (application_id,))
    
    result = cur.fetchone()
    cur.close()

    if not result:
        return jsonify({"error": "Resume not found"}), 404

    filename, mimetype, resume_data = result

    return Response(
        resume_data,
        mimetype=mimetype,
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )
# ===================================

if __name__ == "__main__":
    app.run(debug=True)