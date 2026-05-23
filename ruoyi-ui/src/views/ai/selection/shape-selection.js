import { SelectionBase } from './selection-base';
export class ShapeSelection extends SelectionBase {
    frontCanvas;
    unsubscribe;
    constructor(frontCanvas, onSelection) {
        super(onSelection);
        this.frontCanvas = frontCanvas;
    }
    enable() {
        super.enable();
        this.unsubscribe = this.frontCanvas.onDrawEnd(this.onDrawDone.bind(this));
        this.frontCanvas.activate();
    }
    disable() {
        if (this.unsubscribe) {
            this.unsubscribe();
        }
        super.disable();
        this.frontCanvas.deactivate();
    }
    onDrawDone(shape) {
        this.disable();
        if (this.onSelection) {
            this.onSelection(shape.boundingBox, shape);
        }
    }
}
//# sourceMappingURL=shape-selection.js.map