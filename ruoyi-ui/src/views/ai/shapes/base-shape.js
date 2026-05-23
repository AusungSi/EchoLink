import { linearShade, uid } from '../utils';
export class BaseShape {
    drawingOptions;
    viewer;
    _isDisposed = false;
    _isDrawing = false;
    id = uid();
    hidden = false;
    isHighlighted = false;
    flag = false;
    flag1= false;
    get isDisposed() {
        return this._isDisposed;
    }
    get isDrawing() {
        return this._isDrawing;
    }
    constructor(drawingOptions, viewer) {
      // console.log(this.id+"flagtrue");
      this.flag=true
      this.drawingOptions = drawingOptions;
      this.viewer = viewer;
    }
    dispose() {
        this._isDisposed = true;
    }
    updateDrawingOptions(options) {
      // console.log(this.id+"flag1true");
      this.flag1=true;
      Object.assign(this.drawingOptions, options);
    }
    draw(context2d) {
        this.setDrawOptions(context2d);
        const svg = this.toPath2D();
        context2d.stroke(svg);
        context2d.fill(svg, 'evenodd');
        context2d.save();
    }
    startDrawing() {
        this._isDrawing = true;
    }
    isPointOver(localPoint, context2d) {
        return context2d.isPointInStroke(this.toPath2D(), localPoint.x, localPoint.y);
    }
    toViewerCoords(point) {
        return this.viewer.viewport.imageToViewerElementCoordinates(point.clone());
    }
    setDrawOptions(context2d) {
        context2d.strokeStyle = this.isHighlighted
            ? this.drawingOptions.color
            : linearShade(0.3, this.drawingOptions.color);
        context2d.fillStyle = this.drawingOptions.fill;
        context2d.lineWidth = this.drawingOptions.lineWidth;
    }
    finishDrawing() {
        this._isDrawing = false;
    }
}
//# sourceMappingURL=base-shape.js.map
