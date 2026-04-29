from odoo import api, fields, models


class ServiceRequestLine(models.Model):
    _name = "service.request.line"
    _description = "Chi tiết yêu cầu dịch vụ"

    request_id = fields.Many2one(
        "service.request", string="Yêu cầu", ondelete="cascade"
    )
    product_id = fields.Many2one(
        "product.product",
        string="Dịch vụ",
        domain=[("type", "=", "service")],
        required=True,
    )
    name = fields.Text(string="Mô tả", required=True)
    quantity = fields.Float(string="Số lượng", default=1.0)
    price_unit = fields.Float(string="Đơn giá")
    discount = fields.Float(string="Chiết khấu (%)")
    price_subtotal = fields.Monetary(
        string="Thành tiền", compute="_compute_amount_line", store=True
    )
    currency_id = fields.Many2one(related="request_id.currency_id")

    @api.onchange("product_id")
    def _onchange_product_id(self):
        if self.product_id:
            self.name = self.product_id.display_name
            self.price_unit = self.product_id.lst_price

    @api.depends("quantity", "price_unit", "discount")
    def _compute_amount_line(self):
        for line in self:
            price = line.price_unit * (1 - (line.discount or 0.0) / 100.0)
            line.price_subtotal = line.quantity * price
