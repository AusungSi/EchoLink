import { Point } from '../utils/point';
import { Rect } from '../utils/rect';
import { BaseShape } from './base-shape';
export class RectShape extends BaseShape {
    topLeft = new Point();
    bottomLeft;
    // constructor(drawingOptions,viewer) {
    //   console.log("appendrect");
    //   super(drawingOptions,viewer);
    //   this.drawingOptions=drawingOptions;
    // }
    get boundingBox() {
        const x = Math.min(this.topLeft.x, this.bottomLeft.x);
        const y = Math.min(this.topLeft.y, this.bottomLeft.y);
        const x1 = Math.max(this.topLeft.x, this.bottomLeft.x);
        const y1 = Math.max(this.topLeft.y, this.bottomLeft.y);
        return new Rect(x, y, x1 - x, y1 - y);
    }
    toPath2D() {
        if (!this.bottomLeft) {
            return new Path2D();
        }
        const { x, y } = this.toViewerCoords(this.topLeft);
        const { x: x1, y: y1 } = this.toViewerCoords(this.bottomLeft);
        const path2d = new Path2D();
        path2d.moveTo(0, 0);
        path2d.rect(x, y, x1 - x, y1 - y);
        return path2d;
    }
    onMouseDown(point) {
        if (!this.isDrawing) {
            return;
        }
        this.topLeft = point.clone();
        this.bottomLeft = point.clone();
    }
    onMouseMove(point) {
        if (!this.isDrawing) {
            return;
        }
        this.bottomLeft = point.clone();
    }
    onMouseUp(point) {
        if (!this.isDrawing) {
            return;
        }
        this.finishDrawing();
        if (point) {
            this.onMouseMove(point);
        }
    }
}
//# sourceMappingURL=rect.js.map
