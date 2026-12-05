// Vue 2's `new Vue()` event bus API ($on/$off/$once/$emit) for Vue 3, where
// instance event methods were removed. Each POS app creates its own bus.
//
// "Sticky" events: the POS Profile is announced once when the POS starts. A
// component made later (for example the customer dialog, which is re-made when
// the profile switches the customer row to its two-column layout) would never
// hear it and work with an empty profile. For these events a listener added
// after the event was sent gets the last value straight away (once, just after
// it subscribes).
export const STICKY_EVENTS = ["register_pos_profile", "payments_register_pos_profile"];

export function createEventBus() {
	const handlers = new Map();
	const last = new Map(); // sticky event -> last arguments

	const bus = {
		$on(event, fn) {
			if (Array.isArray(event)) {
				event.forEach((e) => bus.$on(e, fn));
				return bus;
			}
			if (!handlers.has(event)) handlers.set(event, []);
			handlers.get(event).push(fn);
			if (last.has(event)) {
				const args = last.get(event);
				queueMicrotask(() => {
					// still subscribed (not removed in the meantime)?
					if (!(handlers.get(event) || []).includes(fn)) return;
					try {
						fn(...args);
					} catch (e) {
						console.error(`[posawesome] handler for "${event}" failed`, e);
					}
				});
			}
			return bus;
		},
		$once(event, fn) {
			const wrapper = (...args) => {
				bus.$off(event, wrapper);
				fn(...args);
			};
			wrapper._original = fn;
			return bus.$on(event, wrapper);
		},
		$off(event, fn) {
			if (event === undefined) {
				handlers.clear();
				return bus;
			}
			if (Array.isArray(event)) {
				event.forEach((e) => bus.$off(e, fn));
				return bus;
			}
			if (!handlers.has(event)) return bus;
			if (!fn) {
				handlers.delete(event);
				return bus;
			}
			const list = handlers.get(event).filter((h) => h !== fn && h._original !== fn);
			if (list.length) handlers.set(event, list);
			else handlers.delete(event);
			return bus;
		},
		$emit(event, ...args) {
			if (STICKY_EVENTS.includes(event)) last.set(event, args);
			const list = handlers.get(event);
			if (!list) return bus;
			// copy: handlers may unsubscribe while we iterate
			for (const fn of list.slice()) {
				try {
					fn(...args);
				} catch (e) {
					console.error(`[posawesome] handler for "${event}" failed`, e);
				}
			}
			return bus;
		},
		listenerCount(event) {
			return (handlers.get(event) || []).length;
		},
	};
	return bus;
}
