/** @odoo-module */
import {_t} from "@web/core/l10n/translation";
import {registry} from "@web/core/registry";
import {Dropdown} from "@web/core/dropdown/dropdown";
import {DropdownItem} from "@web/core/dropdown/dropdown_item";
import {PlmProductImage} from "@plm/js/product_image/product_image";
import {PlmMany2oneWidget, plmMany2oneField} from "@plm/js/many2one_widget/many2one_widget";

/**
 * PlmProductImage for the users outside engineering (sales, purchases): the
 * image (zoom on hover) and one button per kind of shared document, a menu
 * when the product has more than one of that kind; no linked documents, so
 * the native CAD files are never shown nor downloadable.
 * Here the PDF of the drawings; a module adds its kind by patching `buttons`
 * (plm_web_3d adds the 3D web models) and the server side
 * (product.product._plm_share_documents).
 * A widget uses it in place of PlmProductImage through its components:
 * {PlmProductImage: PlmShareProductImage}.
 */
export class PlmShareProductImage extends PlmProductImage {
    static template = "plm.PlmShareProductImage";
    static components = {...PlmProductImage.components, Dropdown, DropdownItem};
    static infoKind = "share";
    // the server methods that list and open the shared documents; a widget
    // sets its own, and the server decides what it gives (plm_purchase_widget)
    static listMethod = "get_plm_share_documents";
    static openMethod = "action_plm_share_open";

    async fetchInfo(props) {
        return this.orm.call(props.resModel, this.constructor.listMethod, [[props.resId]]);
    }

    get buttons() {
        return [
            {
                kind: "pdf",
                label: _t("PDF"),
                title: _t("Show the PDF of the drawing"),
                icon: "fa fa-file-pdf-o",
                documents: this.state.info.pdf || [],
            },
        ];
    }

    onClick(ev) {
        // the image shows its zoom only
        ev.preventDefault();
        ev.stopPropagation();
    }

    async openDocument(kind, document) {
        const action = await this.orm.call(this.props.resModel, this.constructor.openMethod, [
            [this.props.resId],
            kind,
            document.id,
        ]);
        return this.action.doAction(action);
    }
}

/**
 * plm_many2one_image for the users outside engineering: any product field,
 * with the buttons of the shared documents in place of the linked documents.
 */
export class PlmShareMany2oneWidget extends PlmMany2oneWidget {
    static components = {
        ...PlmMany2oneWidget.components,
        PlmProductImage: PlmShareProductImage,
    };
}

registry.category("fields").add("plm_share_many2one_image", {
    ...plmMany2oneField,
    component: PlmShareMany2oneWidget,
});
