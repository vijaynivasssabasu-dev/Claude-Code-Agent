"""
nivass.py - ASCII Graph Representation of Agentic AI Architecture for Enterprise Incident Management (PagerDuty Scenario)
"""

# ==============================================================================
# REAL-WORLD BUSINESS PROBLEM:
# Cloud infrastructure outage occurs at a major fintech company (e.g., Stripe/Klarna).
# Hundreds of automated alerts flood PagerDuty, causing alert fatigue, slow root-cause 
# analysis, and potential SLA breaches.
#
# AGENTIC AI SOLUTION ARCHITECTURE GRAPH:
# ==============================================================================

ARCHITECTURE_GRAPH = r"""
+-----------------------------------------------------------------------------------+
|                        REAL-WORLD BUSINESS PROBLEM:                               |
|        Cloud Infrastructure Outage & Alert Fatigue at Fintech Enterprise            |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                           1. EVENT INGESTION LAYER                                |
|        [Raw PagerDuty Webhooks / CloudWatch / Datadog Alert Stream]               |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                         2. ORCHESTRATOR / ROUTER AGENT                            |
|             Receives alert stream & decomposes incident complexity                |
+-----------------------------------------------------------------------------------+
                                         |
         +-------------------------------+-------------------------------+
         |                               |                               |
         v                               v                               v
+-----------------------+       +-----------------------+       +-----------------------+
|  3a. LOG PARSER AGENT |       |  3b. METRIC AGENT     |       | 3c. RUNBOOK AGENT     |
|  Searches Kubernetes  |       |  Queries Prometheus   |       | Scans Confluence /    |
|  & App Error Logs     |       |  for CPU/Memory spikes|       | GitHub for past fixes |
+-----------------------+       +-----------------------+       +-----------------------+
         |                               |                               |
         +-------------------------------+-------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                         4. ROOT CAUSE ANALYSIS (RCA) AGENT                        |
|        Synthesizes logs, metrics, and runbooks to diagnose exact failure           |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                         5. GUARDRAILS & POLICY AGENT                              |
|        Validates proposed remediation against safety & compliance rules           |
+-----------------------------------------------------------------------------------+
                                         |
                       [Is Auto-Remediation Safe?]
                       /                         \
                   (YES)                         (NO)
                   /                               \
                  v                                 v
+---------------------------------------+   +---------------------------------------+
|    6a. AUTO-REMEDIATION AGENT         |   |    6b. HUMAN-IN-THE-LOOP (HITL) AGENT |
|    Executes safe scripts via Ansible/ |   |    Pages On-Call Engineer with Slack  |
|    Kubernetes API (e.g., restart pods)|   |    approval button & synthesized RCA  |
+---------------------------------------+   +---------------------------------------+
                  |                                 |
                  +-----------------+---------------+
                                    |
                                    v
+-----------------------------------------------------------------------------------+
|                          7. COMMUNICATION & CLOSING AGENT                         |
|      Auto-resolves PagerDuty incident, updates StatusPage, and logs post-mortem   |
+-----------------------------------------------------------------------------------+
"""


def display_architecture_graph():
    """Prints the neatly formatted ASCII graph of the Agentic AI Architecture."""
    print(ARCHITECTURE_GRAPH)


if __name__ == "__main__":
    display_architecture_graph()
