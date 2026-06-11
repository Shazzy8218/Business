"""
MatchSMB Dashboard — Web monitoring interface for the platform owner.

Built with Flask, provides real-time visibility into:
- Client accounts and balances
- Lead pipeline metrics
- Outreach performance
- Revenue and transaction history

Run with: python -m src.dashboard
"""

import logging
from typing import Optional

from flask import Flask, jsonify, request, render_template_string

from ..configs import get_settings, load_environment
from ..db import (
    get_clients, get_client, get_client_stats, get_daily_metrics,
    get_pending_leads,
)

logger = logging.getLogger(__name__)

# HTML template for dashboard index page
DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>MatchSMB Dashboard</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f7fa; color: #333; }
        .header { background: #1a1a2e; color: #fff; padding: 20px 30px; }
        .header h1 { font-size: 24px; }
        .header p { color: #a0aec0; font-size: 14px; margin-top: 4px; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 30px; }
        .stat-card { background: #fff; border-radius: 8px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
        .stat-card h3 { font-size: 12px; color: #718096; text-transform: uppercase; letter-spacing: 1px; }
        .stat-card .value { font-size: 28px; font-weight: 700; margin-top: 8px; color: #1a1a2e; }
        .card { background: #fff; border-radius: 8px; padding: 20px; margin-bottom: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
        .card h2 { font-size: 16px; margin-bottom: 15px; color: #2d3748; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 10px 12px; text-align: left; border-bottom: 1px solid #e2e8f0; font-size: 14px; }
        th { font-weight: 600; color: #718096; font-size: 12px; text-transform: uppercase; }
        .badge { display: inline-block; padding: 2px 8px; border-radius: 12px; font-size: 12px; font-weight: 600; }
        .badge-active { background: #c6f6d5; color: #22543d; }
        .badge-paused { background: #fefcbf; color: #744210; }
        .badge-new { background: #bee3f8; color: #2a4365; }
        .badge-qualified { background: #c6f6d5; color: #22543d; }
        .nav-links { margin-bottom: 20px; }
        .nav-links a { color: #4299e1; text-decoration: none; margin-right: 15px; font-size: 14px; }
        .nav-links a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <div class="header">
        <h1>MatchSMB Dashboard</h1>
        <p>Autonomous SMB Lead Generation — System Overview</p>
    </div>
    <div class="container">
        <div class="nav-links">
            <a href="/">Overview</a>
            <a href="/clients">Clients</a>
            <a href="/metrics">Metrics</a>
            <a href="/health">Health</a>
        </div>

        <div class="stats-grid">
            <div class="stat-card">
                <h3>Active Clients</h3>
                <div class="value">{{ stats.active_clients }}</div>
            </div>
            <div class="stat-card">
                <h3>Total Leads</h3>
                <div class="value">{{ stats.total_leads }}</div>
            </div>
            <div class="stat-card">
                <h3>Qualified Leads</h3>
                <div class="value">{{ stats.qualified_leads }}</div>
            </div>
            <div class="stat-card">
                <h3>Revenue</h3>
                <div class="value">${{ stats.total_revenue }}</div>
            </div>
        </div>

        <div class="card">
            <h2>Active Clients</h2>
            <table>
                <thead>
                    <tr>
                        <th>Company</th>
                        <th>Contact</th>
                        <th>Status</th>
                        <th>Credits</th>
                        <th>Quota</th>
                        <th>Created</th>
                    </tr>
                </thead>
                <tbody>
                    {% for client in clients %}
                    <tr>
                        <td><strong>{{ client.company_name }}</strong></td>
                        <td>{{ client.contact_email }}</td>
                        <td><span class="badge badge-{{ client.status }}">{{ client.status }}</span></td>
                        <td>{{ client.balance_credits }}</td>
                        <td>{{ client.monthly_quota }}</td>
                        <td>{{ client.created_at[:10] if client.created_at else 'N/A' }}</td>
                    </tr>
                    {% endfor %}
                    {% if not clients %}
                    <tr><td colspan="6" style="text-align:center;color:#a0aec0;">No clients registered yet</td></tr>
                    {% endif %}
                </tbody>
            </table>
        </div>

        <div class="card">
            <h2>Pending Leads (New)</h2>
            <table>
                <thead>
                    <tr><th>Company</th><th>Industry</th><th>Location</th><th>Contact</th><th>Source</th><th>Created</th></tr>
                </thead>
                <tbody>
                    {% for lead in pending_leads %}
                    <tr>
                        <td>{{ lead.company_name }}</td>
                        <td>{{ lead.industry or '—' }}</td>
                        <td>{{ lead.location or '—' }}</td>
                        <td>{{ lead.contact_name or '—' }}</td>
                        <td>{{ lead.source or '—' }}</td>
                        <td>{{ lead.created_at[:10] if lead.created_at else 'N/A' }}</td>
                    </tr>
                    {% endfor %}
                    {% if not pending_leads %}
                    <tr><td colspan="6" style="text-align:center;color:#a0aec0;">No pending leads</td></tr>
                    {% endif %}
                </tbody>
            </table>
        </div>
    </div>
</body>
</html>
"""


from ..agent4_outreach.outreach import OutreachEngine
from ..agent5_monetization.engine import MonetizationEngine

def create_app():
    """Create and configure the Flask dashboard application."""
    settings = get_settings()
    app = Flask(__name__)
    
    outreach_engine = OutreachEngine()
    monetization_engine = MonetizationEngine()

    # Basic auth
    app.config["BASIC_AUTH_USERNAME"] = settings.DASHBOARD_USERNAME
    app.config["BASIC_AUTH_PASSWORD"] = settings.DASHBOARD_PASSWORD

    @app.route("/webhooks/sendgrid/inbound", methods=["POST"])
    def sendgrid_inbound():
        """Handle SendGrid Inbound Parse webhook for email replies."""
        # SendGrid sends multipart/form-data
        from_email = request.form.get("from")
        to_email = request.form.get("to")
        subject = request.form.get("subject")
        text = request.form.get("text")
        
        logger.info("Received inbound email from %s to %s", from_email, to_email)
        
        # In a real system, we'd match the 'to' address or a custom header
        # to find the outreach_log_id. For now, let's assume we can find it
        # by searching the database for the most recent outreach to this sender.
        # This is a simplification.
        
        # Placeholder for finding the right outreach log
        # outreach_log_id = find_outreach_log(from_email, to_email)
        
        # For now, we'll just log it or simulate processing if we had a log ID
        return jsonify({"status": "received"}), 200

    @app.route("/webhooks/sendgrid/events", methods=["POST"])
    def sendgrid_events():
        """Handle SendGrid Event Webhook (opens, clicks, bounces)."""
        events = request.json
        for event in events:
            logger.info("SendGrid Event: %s for %s", event.get("event"), event.get("email"))
            # Update database status for outreach_logs
        return jsonify({"status": "ok"}), 200

    @app.route("/")
    def index():
        """Dashboard overview page."""
        try:
            clients = get_clients(active_only=False)
            pending = get_pending_leads(limit=20)

            # Calculate stats
            active_count = sum(1 for c in clients if c.status == "active")

            # Get daily metrics for total counts
            metrics = get_daily_metrics(days=30)
            total_leads = sum(m.get("outreach_sent", 0) for m in metrics)
            total_replied = sum(m.get("interested", 0) for m in metrics)

            return render_template_string(
                DASHBOARD_HTML,
                stats={
                    "active_clients": active_count,
                    "total_leads": total_leads or len(pending),
                    "qualified_leads": total_replied,
                    "total_revenue": "0.00",
                },
                clients=clients,
                pending_leads=pending,
            )
        except Exception as e:
            logger.error("Dashboard index error: %s", e)
            return f"<h1>Dashboard Error</h1><pre>{e}</pre>", 500

    @app.route("/clients")
    def list_clients():
        """JSON endpoint listing all clients."""
        clients = get_clients(active_only=False)
        return jsonify([c.to_dict() for c in clients])

    @app.route("/clients/<client_id>")
    def client_detail(client_id: str):
        """JSON endpoint for a single client's stats."""
        client = get_client(client_id)
        if not client:
            return jsonify({"error": "Client not found"}), 404
        stats = get_client_stats(client_id)
        return jsonify({"client": client.to_dict(), "stats": stats})

    @app.route("/metrics")
    def metrics_view():
        """JSON endpoint for system metrics."""
        try:
            metrics = get_daily_metrics(days=14)
            return jsonify(metrics)
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/health")
    def health():
        """Health check endpoint."""
        return jsonify({
            "status": "ok",
            "app": "MatchSMB",
            "version": "0.1.0",
        })

    return app


def run_dashboard():
    """Run the dashboard server."""
    load_environment()
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    app = create_app()
    logger.info(
        "Dashboard starting on %s:%d",
        settings.DASHBOARD_HOST, settings.DASHBOARD_PORT,
    )
    app.run(
        host=settings.DASHBOARD_HOST,
        port=settings.DASHBOARD_PORT,
        debug=settings.is_development,
    )


if __name__ == "__main__":
    run_dashboard()