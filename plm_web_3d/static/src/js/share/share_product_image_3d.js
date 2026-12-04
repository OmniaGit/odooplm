/** @odoo-module */
import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { PlmShareProductImage } from "@plm/js/product_image/share_product_image";

// the 3D button of the shared documents, before the PDF one
patch(PlmShareProductImage.prototype, {
    get buttons() {
        const buttons = super.buttons;
        if (this.state.info.web3d) {
            buttons.unshift({
                kind: "web3d",
                label: _t("3D"),
                title: _t("Show the 3D model"),
                icon: "fa fa-cube",
            });
        }
        return buttons;
    },
});
