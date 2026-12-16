/** @odoo-module */
import { registry } from "@web/core/registry";
import {
    ProductLabelSectionAndNoteField,
    productLabelSectionAndNoteField,
} from "@account/components/product_label_section_and_note_field/product_label_section_and_note_field";
import { PlmShareProductImage } from "@plm/js/product_image/share_product_image";

/**
 * PlmShareProductImage of the purchase lines: the server gives the documents
 * from the workflow state of the purchase setting onward.
 */
export class PlmPurchaseShareProductImage extends PlmShareProductImage {
    // its own cache, apart from the sale lines
    static infoKind = "purchase_share";
    static listMethod = "get_plm_purchase_documents";
    static openMethod = "action_plm_purchase_open";
}

/**
 * The product widget of the purchase order lines, with the image of the
 * product and the buttons of its shared documents (PlmShareProductImage of plm).
 */
export class PlmPurchaseOrderLineProductField extends ProductLabelSectionAndNoteField {
    static template = "plm_purchase_widget.PurchaseProductField";
    static components = {
        ...ProductLabelSectionAndNoteField.components,
        PlmProductImage: PlmPurchaseShareProductImage,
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
