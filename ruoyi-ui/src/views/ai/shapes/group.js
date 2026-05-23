import { BaseShape } from './base-shape';
export class GroupShape extends BaseShape {
    toPath2D() {
        const path2D = new Path2D();
        for (const shape of this.shapes) {
            path2D.addPath(shape.toPath2D());
        }
        path2D.closePath();
        return path2D;
    }
}
//# sourceMappingURL=group.js.map