import sys
import os

# Add project root to path when running directly
if __name__ == "__main__":
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.path.insert(0, PROJECT_ROOT)

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime

# Now imports will work
from production.channels.gmail_handler import GmailHandler
from production.channels.whatsapp_handler import WhatsAppHandler
from production.channels.web_form_handler import router as web_form_router

# CREATE app FIRST
app = FastAPI(
    title="Customer Success FTE API",
    description="24/7 AI-powered customer support",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(web_form_router)
gmail_handler = GmailHandler()
whatsapp_handler = WhatsAppHandler()

# THEN add all routes
@app.get("/")
async def root():
    return {
        "message": "Customer Success FTE API is running",
        "version": "2.0.0",
        "endpoints": {
            "health": "/health",
            "metrics": "/metrics/channels",
            "webhooks": {
                "gmail": "/webhooks/gmail",
                "whatsapp": "/webhooks/whatsapp"
            }
        }
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "channels": {
            "email": "active",
            "whatsapp": "active",
            "web_form": "active"
        }
    }

@app.post("/webhooks/gmail")
async def gmail_webhook(request: Request):
    try:
        body = await request.json()
        messages = await gmail_handler.process_notification(body)
        print(f"[GMAIL] Received {len(messages)} messages")
        return {"status": "processed", "count": len(messages)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/webhooks/whatsapp")
async def whatsapp_webhook(request: Request):
    try:
        form_data = await request.form()
        form_dict = dict(form_data)

        customer_phone = form_dict.get("From", "")
        customer_name  = form_dict.get("ProfileName", "Customer")
        message_body   = form_dict.get("Body", "")

        print(f"[WHATSAPP] Message from {customer_phone}: {message_body}")

        msg_lower = message_body.lower().strip()

        if any(word in msg_lower for word in ["hello", "hi", "hey", "salam", "assalam"]):
            reply = f"Hello {customer_name}! Welcome to TechCorp Support. How can I help you today?"

        elif any(word in msg_lower for word in ["password", "login", "cannot login", "reset"]):
            reply = "To reset your password: 1) Go to app.techcorp.io/login 2) Click Forgot Password 3) Enter your email 4) Check inbox for reset link."

        elif any(word in msg_lower for word in ["price", "cost", "pricing", "how much", "plan"]):
            reply = "For pricing, our team will contact you personally. Please share your email and we will send details within 1 hour."

        elif any(word in msg_lower for word in ["human", "agent", "person"]):
            reply = "Connecting you to a human agent now. Please wait 2-3 minutes. Your ticket has been created with high priority."

        elif any(word in msg_lower for word in ["api", "integration", "slack", "github"]):
            reply = "For API support visit docs.techcorp.io/api. API keys are in Settings > Developer. Rate limit is 1000 requests/hour."

        elif any(word in msg_lower for word in ["billing", "invoice", "payment"]):
            reply = "For billing questions email billing@techcorp.io. Our team responds within 24 hours on business days."

        elif any(word in msg_lower for word in ["bug", "broken", "error", "not working"]):
            reply = "I understand you are facing an issue. A ticket has been created. Please describe the exact error you see and our team will fix it asap."

        else:
            reply = f"Thank you for contacting TechCorp Support! We received your message and will respond shortly. Type 'human' to reach a live agent."

        twiml_response = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>{reply}</Message>
</Response>"""

        print(f"[WHATSAPP] Replying: {reply[:80]}...")
        return Response(content=twiml_response, media_type="application/xml")

    except Exception as e:
        print(f"[WHATSAPP ERROR] {e}")
        twiml_response = """<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>Thank you for your message. We received it and will respond shortly. Type human for live support.</Message>
</Response>"""
        return Response(content=twiml_response, media_type="application/xml")

@app.post("/webhooks/whatsapp/status")
async def whatsapp_status(request: Request):
    form_data = await request.form()
    print(f"[WHATSAPP STATUS] {dict(form_data)}")
    return {"status": "received"}

@app.get("/metrics/channels")
async def get_channel_metrics():
    return {
        "email":    {"total_conversations": 0, "escalations": 0},
        "whatsapp": {"total_conversations": 0, "escalations": 0},
        "web_form": {"total_conversations": 0, "escalations": 0}
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)
