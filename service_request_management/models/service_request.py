# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import datetime, timedelta


class ServiceRequest(models.Model):
    _name = "service.request"
    _description = "Yêu cầu dịch vụ"
    _inherit = ["mail.thread", "mail.activity.mixin"]  # Hỗ trợ gửi mail và nhắc việc

    name = fields.Char(
        string="Mã yêu cầu",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
    )
    company_id = fields.Many2one(
        "res.company",
        string="Công ty",
        required=True,
        default=lambda self: self.env.company,
    )
    customer_id = fields.Many2one(
        comodel_name="res.partner",
        string="Khách hàng",
        required=True,
        change_default=True,
        index=True,
        tracking=1,
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]",
    )
    # service_type = fields.Selection(
    #     [("repair", "Sửa chữa"), ("consulting", "Tư vấn"), ("installation", "Lắp đặt")],
    #     string="Loại dịch vụ",
    #     default="consulting",
    # )
    description = fields.Text(string="Mô tả")
    request_date = fields.Datetime(string="Ngày yêu cầu", default=fields.Datetime.now)
    deadline = fields.Datetime(string="Hạn chót")
    state = fields.Selection(
        [
            ("draft", "Nháp"),
            ("submitted", "Đã gửi"),
            ("approved", "Đã duyệt"),
            ("done", "Hoàn thành"),
            ("cancelled", "Đã hủy"),
        ],
        string="Trạng thái",
        default="draft",
        tracking=True,
    )
    assigned_to = fields.Many2one("res.users", string="Người phụ trách")
    amount_estimate = fields.Monetary(
        string="Phí ước tính", compute="_compute_amount_total", store=True
    )
    note = fields.Text(string="Ghi chú")

    # thêm các trường liên quan đến sale.order.line
    service_category_id = fields.Many2one(
        "product.category", string="Nhóm dịch vụ", domain=[("parent_id", "!=", False)]
    )
    request_line_ids = fields.One2many(
        "service.request.line", "request_id", string="Chi tiết dịch vụ"
    )

    amount_total = fields.Monetary(
        string="Tổng tiền", compute="_compute_amount_total", store=True
    )
    currency_id = fields.Many2one(
        "res.currency", default=lambda self: self.env.company.currency_id
    )

    @api.depends("request_line_ids.price_subtotal")
    def _compute_amount_total(self):
        for record in self:
            total = sum(line.price_subtotal for line in record.request_line_ids)
            record.amount_estimate = total
            if hasattr(record, "amount_total"):
                record.amount_total = total

    @api.constrains("request_date", "deadline")
    def _check_dates(self):
        for record in self:
            if record.request_date and record.deadline:
                if record.deadline < record.request_date:
                    raise ValidationError(
                        _("Hạn chốt (%s) không được nhỏ hơn ngày bắt đầu (%s)!")
                        % (record.deadline, record.request_date)
                    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", _("New")) == _("New"):
                vals["name"] = self.env["ir.sequence"].next_by_code(
                    "service.request"
                ) or _("New")
        return super().create(vals_list)

    def _send_request_email(self):
        template = self.env.ref(
            "service_request_management.email_template_service_request",
            raise_if_not_found=False,
        )
        if template:
            for record in self:
                template.send_mail(record.id, force_send=True)

    def action_submit(self):
        for record in self:
            record._check_dates()
            if not record.customer_id:
                raise ValidationError(
                    _("Bạn không thể gửi yêu cầu nếu chưa chọn Khách hàng!")
                )
            record.state = "submitted"
            record._send_request_email()

    def action_approve(self):
        for record in self:
            if not record.assigned_to:
                raise ValidationError(
                    _("Vui lòng chỉ định Người phụ trách trước khi duyệt yêu cầu!")
                )
            record.state = "approved"
            record._send_request_email()

    def action_done(self):
        self.state = "done"

    def action_cancel(self):
        self.state = "cancelled"

    def action_draft(self):
        self.state = "draft"

    def get_portal_url(self):
        base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url")
        return f"{base_url}/web#id={self.id}&model=service.request&view_type=form"

    @api.model
    def _cron_deadline_reminder(self):
        # Tính toán thời điểm ngày mai
        tomorrow = datetime.now() + timedelta(days=1)
        date_start = tomorrow.replace(hour=0, minute=0, second=0)
        date_end = tomorrow.replace(hour=23, minute=59, second=59)

        # Tìm các request thỏa mãn điều kiện:
        # 1. Deadline trong ngày mai
        # 2. Trạng thái không phải 'done' hoặc 'cancelled'
        reminder_requests = self.search(
            [
                ("deadline", ">=", date_start),
                ("deadline", "<=", date_end),
                ("state", "not in", ["done", "cancelled"]),
            ]
        )

        template = self.env.ref(
            "service_request_management.email_template_service_reminder",
            raise_if_not_found=False,
        )
        if template:
            for request in reminder_requests:
                request.message_post(
                    body=_("Hệ thống đã gửi email nhắc nhở thời hạn cho yêu cầu này.")
                )
                template.send_mail(request.id, force_send=True)
