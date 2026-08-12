"""
Sentinel Edge AI Security System
Asynchronous Threat Alert & Dispatcher Service
"""

import os
import json
import logging
import asyncio
import urllib.request
import urllib.parse
from typing import Dict, Any, Optional

logger = logging.getLogger("sentinel.dispatcher")


class AlertDispatcher:
    """Asynchronous notification dispatcher for security alerts.

    Sends real-time threat notifications via HTTP Webhooks and Telegram Bot API
    without blocking the core AI inference pipeline.
    """

    def __init__(self):
        self.webhook_url: Optional[str] = os.environ.get("SENTINEL_WEBHOOK_URL")
        self.telegram_bot_token: Optional[str] = os.environ.get("SENTINEL_TELEGRAM_BOT_TOKEN")
        self.telegram_chat_id: Optional[str] = os.environ.get("SENTINEL_TELEGRAM_CHAT_ID")

    def send_webhook_sync(self, url: str, payload: Dict[str, Any]):
        """Synchronous HTTP POST helper to execute inside a worker thread."""
        try:
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=data,
                headers={"Content-Type": "application/json", "User-Agent": "Sentinel-C4-Dispatcher/2.0"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                logger.info(f"Webhook dispatched to {url} - Status {resp.status}")
        except Exception as e:
            logger.error(f"Failed to dispatch webhook to {url}: {e}")

    def send_telegram_sync(self, message: str):
        """Synchronous Telegram message dispatcher."""
        if not self.telegram_bot_token or not self.telegram_chat_id:
            return
        try:
            url = f"https://api.telegram.org/bot{self.telegram_bot_token}/sendMessage"
            payload = {
                "chat_id": self.telegram_chat_id,
                "text": message,
                "parse_mode": "Markdown"
            }
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                logger.info(f"Telegram notification sent to chat {self.telegram_chat_id}")
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")

    async def dispatch_alert(self, alert_metadata: Dict[str, Any]):
        """Dispatches threat alert asynchronously to registered channels."""
        camera_id = alert_metadata.get("camera_id", "UNKNOWN")
        camera_name = alert_metadata.get("camera_name", f"Camera {camera_id}")
        threat_level = alert_metadata.get("threat_level", 0.0)
        reasons = ", ".join(alert_metadata.get("reasons", ["Amenaza detectada"]))

        msg = (
            f"🚨 *SENTINEL C4 - ALERTA CRÍTICA DE SEGURIDAD* 🚨\n\n"
            f"📹 *Cámara:* {camera_name} (ID: {camera_id})\n"
            f"⚠️ *Nivel de Riesgo:* {int(threat_level * 100)}%\n"
            f"🔍 *Causa:* {reasons}\n"
            f"⏰ *Timestamp:* {alert_metadata.get('timestamp')}\n\n"
            f"Por favor revise la consola de comando y la galería de evidencia."
        )

        tasks = []

        if self.webhook_url:
            payload = {
                "event": "THREAT_DETECTED",
                "severity": "CRITICAL",
                "data": alert_metadata
            }
            tasks.append(asyncio.to_thread(self.send_webhook_sync, self.webhook_url, payload))

        if self.telegram_bot_token and self.telegram_chat_id:
            tasks.append(asyncio.to_thread(self.send_telegram_sync, msg))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
            logger.info(f"Alert dispatch completed for Camera {camera_id}")


dispatcher = AlertDispatcher()
