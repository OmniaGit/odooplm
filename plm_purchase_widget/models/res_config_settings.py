from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    plm_purchase_widget_from_state = fields.Selection(
        [("draft", "Draft"), ("confirmed", "Confirmed"), ("released", "Released")],
        string="Documents shown from state",
        default="draft",
        config_parameter="plm_purchase_widget.from_state",
        help="The purchase order lines show the PDF and 3D documents from this "
        "workflow state onward; under modify counts as released.",
    )
