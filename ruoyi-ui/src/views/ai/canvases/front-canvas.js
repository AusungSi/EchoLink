import { Drawer } from '../drawer/draw-shape';
import { Point } from '../utils/point';
import { CanvasBase } from './canvas-base';
export class FrontCanvas extends CanvasBase {
    viewer;
    isActivated = false;
    drawer;
    onDrawEndCallbacks = [];
    constructor(viewer) {
        super();
        this.viewer = viewer;
        this.drawer = new Drawer(viewer);
        this.init();
    }
    executeDrawEndCallback(shape) {
        this.onDrawEndCallbacks.map((cb) => cb(shape));
    }
    init() {
        this.canvas.addEventListener('mousedown', this.onMouseDown.bind(this), false);
        this.canvas.addEventListener('mousemove', this.onMouseMove.bind(this), false);
        this.canvas.addEventListener('mouseup', this.onMouseUp.bind(this), false);
    }
    dispose() {
        this.canvas.removeEventListener('mousedown', this.onMouseDown.bind(this));
        this.canvas.removeEventListener('mousemove', this.onMouseMove.bind(this));
        this.canvas.removeEventListener('mouseup', this.onMouseUp.bind(this));
    }
    onMouseDown(event) {
        this.clear();
        const point = this.getCoordsFromMouseEvent(event);
        const boundPoint = this.keepInBounds(point.clone());
        if (point.x !== boundPoint.x ||
            point.y !== boundPoint.y) {
            console.log('out of bounds', {
                point,
                boundPoint,
            });
            return;
        }
        const drawingShape = this.drawer.onMouseDown(point);
        this.add(drawingShape);
        this.checkIfDrawingFinished(drawingShape);
        this.requestUpdate();
    }
    onMouseUp(event) {
        const point = this.getCoordsFromMouseEvent(event);
        this.keepInBounds(point);
        const drawnShape = this.drawer.onMouseUp(point);
        this.checkIfDrawingFinished(drawnShape);
        this.requestUpdate();
    }
    onMouseMove(event) {
        if (!this.drawer.drawing) {
            return;
        }
        const point = this.getCoordsFromMouseEvent(event);
        this.keepInBounds(point);
        const shape = this.drawer.onMouseMove(point);
        this.checkIfDrawingFinished(shape);
        this.requestUpdate();
    }
    keepInBounds(point) {
        const { x: width, y: height } = this.viewer.world
            .getItemAt(0)
            .getContentSize();
        point.x = Math.max(0, Math.min(point.x, width ?? 0));
        point.y = Math.max(0, Math.min(point.y, height ?? 0));
        return point;
    }
    deactivate() {
        this.drawer?.reset();
        this.clear();
        return super.deactivate();
    }
    onDrawEnd(callback) {
        this.onDrawEndCallbacks.push(callback);
        return () => this.offDrawEnd.apply(this, [callback]);
    }
    offDrawEnd(callback) {
        this.onDrawEndCallbacks =
            this.onDrawEndCallbacks.filter((cb) => cb !== callback);
    }
    getCoordsFromMouseEvent(event) {
        const point = new Point(event.pageX, event.pageY);
        return this.viewer?.viewport.windowToImageCoordinates(point);
    }
    checkIfDrawingFinished(drawnShape) {
        if (!this.drawer.drawing) {
            this.remove(drawnShape);
            this.executeDrawEndCallback(drawnShape);
        }
    }
}
//# sourceMappingURL=front-canvas.js.map