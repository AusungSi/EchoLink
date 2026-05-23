import { OsdSelectionHandler } from './handler';
import { ShapeSelection } from '../selection/shape-selection';
export function wrapSelectionCallback(viewer, options) {
    if (options.keep) {
        const originalCallback = options.onSelection;
        options.onSelection = (rect, shape) => {
            viewer.selectionHandler.addShape(shape);
            return originalCallback(rect, shape);
        };
    }
    return options.onSelection;
}
export function selection(options) {
    this.initSelection();
    return new ShapeSelection(this.selectionHandler.frontCanvas, wrapSelectionCallback(this, options));
}
export function initSelection() {
    if (!this.selectionHandler) {
        this.selectionHandler = new OsdSelectionHandler(this);
    }
}
// eslint-disable-next-line @typescript-eslint/ban-ts-comment
// @ts-ignore
// eslint-disable-next-line prettier/prettier
window.OsdSelectionPlugin = { selection, initSelection };
//# sourceMappingURL=selection.js.map