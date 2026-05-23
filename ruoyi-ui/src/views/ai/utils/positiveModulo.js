export const positiveModulo = (number, modulo) => {
    let result = number % modulo;
    if (result < 0) {
        result += modulo;
    }
    return result;
};
//# sourceMappingURL=positiveModulo.js.map