/** @odoo-module */
import { registry } from "@web/core/registry";
import {
    ProductLabelSectionAndNoteField,
    productLabelSectionAndNoteField,
} from "@account/components/product_label_section_and_note_field/product_label_section_and_note_field";
import { PlmShareProductImage } from "@plm/js/product_image/share_product_image";

/**
 * The product widget of the purchase order lines, with the image of the
 * product and the buttons of its shared documents (PlmShareProductImage of plm).
 */
export class PlmPurchaseOrderLineProductField extends ProductLabelSectionAndNoteField {
    static template = "plm_purchase_widget.PurchaseProductField";
    static components = {
        ...ProductLabelSectionAndNoteField.components,
        PlmProductImage: PlmShareProductImage,
    };

    get plmProductImageProps() {
        const value = this.props.record.data[this.props.name];
        return {
            resModel: this.props.record.fields[this.props.name].relation,
            resId: (value && value.id) || false,
        };
    }
}

registry.category("fields").add("plm_pol_product_many2one", {
    ...productLabelSectionAndNoteField,
    component: PlmPurchaseOrderLineProductField,
});
