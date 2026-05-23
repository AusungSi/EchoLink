import { positiveModulo } from './positiveModulo';
class PointImplementation {
    x;
    y;
    constructor(x = 0, y = 0) {
        this.x = x;
        this.y = y;
    }
    apply(func) {
        return new PointImplementation(func(this.x), func(this.y));
    }
    clone() {
        return new PointImplementation(this.x, this.y);
    }
    distanceTo(point) {
        return Math.sqrt(Math.pow(this.x - point.x, 2) +
            Math.pow(this.y - point.y, 2));
    }
    divide(factor) {
        return new PointImplementation(this.x / factor, this.y / factor);
    }
    equals(point) {
        return (point instanceof PointImplementation &&
            this.x === point.x &&
            this.y === point.y);
    }
    minus(point) {
        return new PointImplementation(this.x - point.x, this.y - point.y);
    }
    negate() {
        return new PointImplementation(-this.x, -this.y);
    }
    plus(point) {
        return new PointImplementation(this.x + point.x, this.y + point.y);
    }
    rotate(degrees, pivot) {
        pivot = pivot || new PointImplementation(0, 0);
        let cos;
        let sin;
        // Avoid float computations when possible
        if (degrees % 90 === 0) {
            const d = positiveModulo(degrees, 360);
            switch (d) {
                case 0:
                    cos = 1;
                    sin = 0;
                    break;
                case 90:
                    cos = 0;
                    sin = 1;
                    break;
                case 180:
                    cos = -1;
                    sin = 0;
                    break;
                case 270:
                    cos = 0;
                    sin = -1;
                    break;
            }
        }
        else {
            const angle = (degrees * Math.PI) / 180.0;
            cos = Math.cos(angle);
            sin = Math.sin(angle);
        }
        const x = cos * (this.x - pivot.x) -
            sin * (this.y - pivot.y) +
            pivot.x;
        const y = sin * (this.x - pivot.x) +
            cos * (this.y - pivot.y) +
            pivot.y;
        return new PointImplementation(x, y);
    }
    squaredDistanceTo(point) {
        return (Math.pow(this.x - point.x, 2) +
            Math.pow(this.y - point.y, 2));
    }
    times(factor) {
        return new PointImplementation(this.x * factor, this.y * factor);
    }
    toString() {
        return ('(' +
            Math.round(this.x * 100) / 100 +
            ',' +
            Math.round(this.y * 100) / 100 +
            ')');
    }
}
let point = PointImplementation;
// eslint-disable-next-line @typescript-eslint/ban-ts-comment
//@ts-ignore
let osd = window?.OpenSeadragon;
// eslint-disable-next-line @typescript-eslint/ban-ts-comment
//@ts-ignore
if (!osd) {
    // eslint-disable-next-line @typescript-eslint/ban-ts-comment
    //@ts-ignore
    osd = require('openseadragon');
}
// eslint-disable-next-line @typescript-eslint/ban-ts-comment
// @ts-ignore
point = osd?.Point ?? PointImplementation;
// eslint-disable-next-line @typescript-eslint/naming-convention
export const Point = point;
//# sourceMappingURL=point.js.map