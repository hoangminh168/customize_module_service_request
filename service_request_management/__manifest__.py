# -*- coding: utf-8 -*-
{
    "name": "service_request_management",
    "summary": "Quản lý yêu cầu dịch vụ nội bộ",
    "description": """
Long description of module's purpose
    """,
    "author": "My Company",
    "website": "https://www.yourcompany.com",
    "category": "Services",
    "version": "1.0",
    "depends": ["base", "mail", "resource", "product"],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "data/ir_sequence_data.xml",
        "data/ir_cron_data.xml",
        "report/service_request_report.xml",
        "views/views.xml",
        "views/templates.xml",
        "data/mail_template_data.xml",
        "data/mail_reminder_template_data.xml",
    ],
    "installable": True,
    "application": True,
}
