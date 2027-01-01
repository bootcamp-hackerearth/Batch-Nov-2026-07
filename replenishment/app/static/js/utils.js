"use strict";

window.RetailFlowUtils = (() => {
    function debounce(callback, delay = 300) {
        let timer;

        function debounced(...args) {
            clearTimeout(timer);

            timer = setTimeout(() => {
                timer = undefined;
                callback.apply(this, args);
            }, delay);
        }

        debounced.cancel = function () {
            clearTimeout(timer);
            timer = undefined;
        };

        return debounced;
    }

    return { debounce };
})();