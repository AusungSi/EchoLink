import { Rect } from '../utils/rect';
import { GroupShape } from './group';
import { LineShape } from './line';
import { PointShape } from './point';
const KEYCODE_ESC = 'Escape';
export class PolygonShape extends GroupShape {
    static closingDistance = 7;
    pointShapes = [];
    lineShapes = [];
    get shapes() {
        return [...this.pointShapes, ...this.lineShapes];
    }
    get points() {
        return this.pointShapes.map((point) => point.point);
    }
    get lastLine() {
        const [lastLine] = this.lineShapes.slice(-1);
        return lastLine;
    }
    get lastPoint() {
        const [lastPoint] = this.pointShapes.slice(-1);
        return lastPoint;
    }
    get closingDistance() {
        return PolygonShape.closingDistance;
    }
    get boundingBox() {
        const x = Math.min(...this.points.map((p) => p.x));
        const y = Math.min(...this.points.map((p) => p.y));
        const x1 = Math.max(...this.points.map((p) => p.x));
        const y1 = Math.max(...this.points.map((p) => p.y));
        return new Rect(x, y, x1 - x, y1 - y);
    }
    createLine(point) {
        const newline = new LineShape(this.drawingOptions, this.viewer);
        newline.from = point;
        this.lineShapes.push(newline);
    }
    createPoint(point) {
        const newPoint = new PointShape(this.drawingOptions, this.viewer);
        newPoint.point = point;
        this.pointShapes.push(newPoint);
    }
    addPoint(point) {
        this.createPoint(point);
        this.createLine(point);
        this.lastLine.to = point.clone();
    }
    checkIfClosingNeeded() {
        if (this.points.length < 3) {
            return;
        }
        const [firstPoint] = this.points;
        const lastPoint = this.lastLine.to;
        if (this.toViewerCoords(firstPoint).distanceTo(this.toViewerCoords(lastPoint)) < this.closingDistance) {
            this.finishDrawing();
        }
    }
    onKey(event) {
        if (event.code === KEYCODE_ESC) {
            this.onKeyEsc();
        }
    }
    onKeyEsc() {
        this.finishDrawing();
    }
    closePolygon() {
        const [firstPoint] = this.points;
        this.lastLine.to = firstPoint;
    }
    initKeyListener() {
        document.addEventListener('keyup', this.onKey.bind(this), false);
    }
    disposeKeyListener() {
        document.removeEventListener('keyup', this.onKey.bind(this));
    }
    startDrawing() {
        this.initKeyListener();
        super.startDrawing();
    }
    finishDrawing() {
        this.disposeKeyListener();
        this.closePolygon();
        super.finishDrawing();
        this.viewer.selectionHandler.frontCanvas.checkIfDrawingFinished(this);
    }
    onMouseDown(point) {
        if (!this.isDrawing) {
            return;
        }
        if (this.lastLine) {
            this.lastLine.to = point;
        }
        if (this.points.length > 2) {
            this.checkIfClosingNeeded();
        }
        if (this.isDrawing) {
            this.addPoint(point.clone());
        }
    }
    onMouseMove(point) {
        if (!this.isDrawing) {
            return;
        }
        if (this.lastLine) {
            this.lastLine.to = point.clone();
        }
    }
    onMouseUp() {
        return;
    }
}
//# sourceMappingURL=polygon.js.map