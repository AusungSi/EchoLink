import { BrushShape } from '../shapes';
import { PolygonShape } from '../shapes/polygon';
import { RectShape } from '../shapes/rect';
export var ShapeNames;
var ShapeColor;
ShapeColor='rgb(200,0,0)';

(function (ShapeNames) {
    ShapeNames["RectShape"] = "RectShape";
    ShapeNames["PolygonShape"] = "PolygonShape";
    ShapeNames["BrushShape"] = "BrushShape";
})(ShapeNames || (ShapeNames = {}));
const predefinedShapes = [
    { name: ShapeNames.RectShape, value: RectShape },
    { name: ShapeNames.PolygonShape, value: PolygonShape },
    { name: ShapeNames.BrushShape, value: BrushShape },
];
var defaultDrawingOptions = {
    color: ShapeColor,
    lineWidth: 2,
    fill: 'rgba(220,220,220,0.2)',
};
export function ColorChange(Color){
    ShapeColor=Color;
    defaultDrawingOptions.color=ShapeColor;
}
export class Drawer {
    viewer;
    shapes = new Map();
    drawerActiveShape;
    activeShape;
    drawOptions = defaultDrawingOptions;
    constructor(viewer) {
        this.viewer = viewer;
        predefinedShapes.map((shape) => {
            this.addShape(shape.name, shape.value);
        });
        this.setDrawerShape(ShapeNames.RectShape);
    }
    get drawing() {
        return (this.activeShape && this.activeShape.isDrawing);
    }
    addShape(name, shapeConstructor) {
        this.shapes.set(name, shapeConstructor);
    }
    setDrawerShape(name) {
        if (this.shapes.has(name)) {
            this.drawerActiveShape = name;
        }
        else {
            throw new Error(`no shape found with name ${name}`);
        }
    }
    getNewShape() {
        const shapeConstructor = this.shapes.get(this.drawerActiveShape);
        if (!shapeConstructor) {
            throw new Error(`no constructor found for ${this.drawerActiveShape}`);
        }
        return new shapeConstructor(this.drawOptions, this.viewer);
    }
    onMouseDown(point) {
        if (this.activeShape &&
            !this.activeShape.isDrawing) {
            this.activeShape = undefined;
        }
        if (!this.activeShape) {
            this.activeShape = this.getNewShape();
            this.activeShape.startDrawing();
        }
        this.activeShape.onMouseDown(point);
        return this.activeShape;
    }
    onMouseMove(point) {
        if (!this.activeShape ||
            !this.activeShape.isDrawing) {
            return;
        }
        this.activeShape.onMouseMove(point);
        return this.activeShape;
    }
    onMouseUp(point) {
        if (!this.activeShape ||
            !this.activeShape.isDrawing) {
            return;
        }
        this.activeShape.onMouseUp(point);
        const drawnShape = this.activeShape;
        return drawnShape;
    }
    reset() {
        this.activeShape = undefined;
    }
}
//# sourceMappingURL=draw-shape.js.map
