/** @odoo-module */
import { registry } from "@web/core/registry";
import {
    SaleOrderLineProductField,
    saleOrderLineProductField,
} from "@sale/js/sale_product_field";
import { PlmShareProductImage } from "@plm/js/product_image/share_product_image";

/**
 * The product widget of the sale order lines, with the image of the product
 * and the buttons of its shared documents (PlmShareProductImage of plm).
 */
export class PlmSaleOrderLineProductField extends SaleOrderLineProductField {
    static template = "plm_sale_widget.SaleProductField";
    static components = {
        ...SaleOrderLineProductField.components,
        PlmProductImage: PlmShareProductImage,
    };

    get plmProductImageProps() {
        return {
            resModel: this.relation,
            resId: (this.value && this.value.id) || false,
        };
    }
}

registry.category("fields").add("plm_sol_product_many2one", {
    ...saleOrderLineProductField,
    component: PlmSaleOrderLineProductField,
});
