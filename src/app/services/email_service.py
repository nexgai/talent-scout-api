import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from dotenv import load_dotenv

load_dotenv()
EXAM_UI_BASE_PATH = str(os.getenv('EXAM_UI_BASE_PATH'))
def email_body(job_title, interview_link):
    return f"""
Hello,

As you are shortlisted for {job_title} role.
And invited to attend an online interview.

Interview Link:
{EXAM_UI_BASE_PATH}?token={interview_link}

Best regards,
Nexgai Hiring Team
"""
def send_email(interview_details, candidate_details):
    try:
        # Create message
        msg = MIMEMultipart()
        msg["From"] = str(os.getenv('SENDER_EMAIL'))
        msg["To"] = candidate_details['email']
        msg["Subject"] = f'Interview Invitation for {candidate_details['job_title']}'
        
        body = email_body(candidate_details['job_title'], interview_details['token'])
        
        msg.attach(MIMEText(body, "plain"))
        
        # Connect to SMTP server
        with smtplib.SMTP("smtp.mail.yahoo.com", 587) as server:
            server.starttls()
            server.login(str(os.getenv('SENDER_EMAIL')), str(os.getenv('SENDER_PASSWORD')))
            server.send_message(msg)

        return True

    except Exception as e:
            print("Email send failed:", str(e))
            return False

if __name__ == '__main__':
    send_email({'token': 'abc'}, {'job_title': 'AI engineer', 'candidate_name': 'Jay', 'email': 'jay.kamdar@nexgai.com'})