var jsxRuntime = {exports: {}};

var reactJsxRuntime_production = {};

/**
 * @license React
 * react-jsx-runtime.production.js
 *
 * Copyright (c) Meta Platforms, Inc. and affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

var hasRequiredReactJsxRuntime_production;

function requireReactJsxRuntime_production () {
	if (hasRequiredReactJsxRuntime_production) return reactJsxRuntime_production;
	hasRequiredReactJsxRuntime_production = 1;
	var REACT_ELEMENT_TYPE = Symbol.for("react.transitional.element"),
	  REACT_FRAGMENT_TYPE = Symbol.for("react.fragment");
	function jsxProd(type, config, maybeKey) {
	  var key = null;
	  void 0 !== maybeKey && (key = "" + maybeKey);
	  void 0 !== config.key && (key = "" + config.key);
	  if ("key" in config) {
	    maybeKey = {};
	    for (var propName in config)
	      "key" !== propName && (maybeKey[propName] = config[propName]);
	  } else maybeKey = config;
	  config = maybeKey.ref;
	  return {
	    $$typeof: REACT_ELEMENT_TYPE,
	    type: type,
	    key: key,
	    ref: void 0 !== config ? config : null,
	    props: maybeKey
	  };
	}
	reactJsxRuntime_production.Fragment = REACT_FRAGMENT_TYPE;
	reactJsxRuntime_production.jsx = jsxProd;
	reactJsxRuntime_production.jsxs = jsxProd;
	return reactJsxRuntime_production;
}

var hasRequiredJsxRuntime;

function requireJsxRuntime () {
	if (hasRequiredJsxRuntime) return jsxRuntime.exports;
	hasRequiredJsxRuntime = 1;

	{
	  jsxRuntime.exports = requireReactJsxRuntime_production();
	}
	return jsxRuntime.exports;
}

var jsxRuntimeExports = requireJsxRuntime();

var client$1 = {exports: {}};

var reactDomClient_production = {};

var scheduler = {exports: {}};

var scheduler_production = {};

/**
 * @license React
 * scheduler.production.js
 *
 * Copyright (c) Meta Platforms, Inc. and affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

var hasRequiredScheduler_production;

function requireScheduler_production () {
	if (hasRequiredScheduler_production) return scheduler_production;
	hasRequiredScheduler_production = 1;
	(function (exports) {
		function push(heap, node) {
		  var index = heap.length;
		  heap.push(node);
		  a: for (; 0 < index; ) {
		    var parentIndex = (index - 1) >>> 1,
		      parent = heap[parentIndex];
		    if (0 < compare(parent, node))
		      (heap[parentIndex] = node), (heap[index] = parent), (index = parentIndex);
		    else break a;
		  }
		}
		function peek(heap) {
		  return 0 === heap.length ? null : heap[0];
		}
		function pop(heap) {
		  if (0 === heap.length) return null;
		  var first = heap[0],
		    last = heap.pop();
		  if (last !== first) {
		    heap[0] = last;
		    a: for (
		      var index = 0, length = heap.length, halfLength = length >>> 1;
		      index < halfLength;

		    ) {
		      var leftIndex = 2 * (index + 1) - 1,
		        left = heap[leftIndex],
		        rightIndex = leftIndex + 1,
		        right = heap[rightIndex];
		      if (0 > compare(left, last))
		        rightIndex < length && 0 > compare(right, left)
		          ? ((heap[index] = right),
		            (heap[rightIndex] = last),
		            (index = rightIndex))
		          : ((heap[index] = left),
		            (heap[leftIndex] = last),
		            (index = leftIndex));
		      else if (rightIndex < length && 0 > compare(right, last))
		        (heap[index] = right), (heap[rightIndex] = last), (index = rightIndex);
		      else break a;
		    }
		  }
		  return first;
		}
		function compare(a, b) {
		  var diff = a.sortIndex - b.sortIndex;
		  return 0 !== diff ? diff : a.id - b.id;
		}
		exports.unstable_now = void 0;
		if ("object" === typeof performance && "function" === typeof performance.now) {
		  var localPerformance = performance;
		  exports.unstable_now = function () {
		    return localPerformance.now();
		  };
		} else {
		  var localDate = Date,
		    initialTime = localDate.now();
		  exports.unstable_now = function () {
		    return localDate.now() - initialTime;
		  };
		}
		var taskQueue = [],
		  timerQueue = [],
		  taskIdCounter = 1,
		  currentTask = null,
		  currentPriorityLevel = 3,
		  isPerformingWork = false,
		  isHostCallbackScheduled = false,
		  isHostTimeoutScheduled = false,
		  needsPaint = false,
		  localSetTimeout = "function" === typeof setTimeout ? setTimeout : null,
		  localClearTimeout = "function" === typeof clearTimeout ? clearTimeout : null,
		  localSetImmediate = "undefined" !== typeof setImmediate ? setImmediate : null;
		function advanceTimers(currentTime) {
		  for (var timer = peek(timerQueue); null !== timer; ) {
		    if (null === timer.callback) pop(timerQueue);
		    else if (timer.startTime <= currentTime)
		      pop(timerQueue),
		        (timer.sortIndex = timer.expirationTime),
		        push(taskQueue, timer);
		    else break;
		    timer = peek(timerQueue);
		  }
		}
		function handleTimeout(currentTime) {
		  isHostTimeoutScheduled = false;
		  advanceTimers(currentTime);
		  if (!isHostCallbackScheduled)
		    if (null !== peek(taskQueue))
		      (isHostCallbackScheduled = true),
		        isMessageLoopRunning ||
		          ((isMessageLoopRunning = true), schedulePerformWorkUntilDeadline());
		    else {
		      var firstTimer = peek(timerQueue);
		      null !== firstTimer &&
		        requestHostTimeout(handleTimeout, firstTimer.startTime - currentTime);
		    }
		}
		var isMessageLoopRunning = false,
		  taskTimeoutID = -1,
		  frameInterval = 5,
		  startTime = -1;
		function shouldYieldToHost() {
		  return needsPaint
		    ? true
		    : exports.unstable_now() - startTime < frameInterval
		      ? false
		      : true;
		}
		function performWorkUntilDeadline() {
		  needsPaint = false;
		  if (isMessageLoopRunning) {
		    var currentTime = exports.unstable_now();
		    startTime = currentTime;
		    var hasMoreWork = true;
		    try {
		      a: {
		        isHostCallbackScheduled = !1;
		        isHostTimeoutScheduled &&
		          ((isHostTimeoutScheduled = !1),
		          localClearTimeout(taskTimeoutID),
		          (taskTimeoutID = -1));
		        isPerformingWork = !0;
		        var previousPriorityLevel = currentPriorityLevel;
		        try {
		          b: {
		            advanceTimers(currentTime);
		            for (
		              currentTask = peek(taskQueue);
		              null !== currentTask &&
		              !(
		                currentTask.expirationTime > currentTime && shouldYieldToHost()
		              );

		            ) {
		              var callback = currentTask.callback;
		              if ("function" === typeof callback) {
		                currentTask.callback = null;
		                currentPriorityLevel = currentTask.priorityLevel;
		                var continuationCallback = callback(
		                  currentTask.expirationTime <= currentTime
		                );
		                currentTime = exports.unstable_now();
		                if ("function" === typeof continuationCallback) {
		                  currentTask.callback = continuationCallback;
		                  advanceTimers(currentTime);
		                  hasMoreWork = !0;
		                  break b;
		                }
		                currentTask === peek(taskQueue) && pop(taskQueue);
		                advanceTimers(currentTime);
		              } else pop(taskQueue);
		              currentTask = peek(taskQueue);
		            }
		            if (null !== currentTask) hasMoreWork = !0;
		            else {
		              var firstTimer = peek(timerQueue);
		              null !== firstTimer &&
		                requestHostTimeout(
		                  handleTimeout,
		                  firstTimer.startTime - currentTime
		                );
		              hasMoreWork = !1;
		            }
		          }
		          break a;
		        } finally {
		          (currentTask = null),
		            (currentPriorityLevel = previousPriorityLevel),
		            (isPerformingWork = !1);
		        }
		        hasMoreWork = void 0;
		      }
		    } finally {
		      hasMoreWork
		        ? schedulePerformWorkUntilDeadline()
		        : (isMessageLoopRunning = false);
		    }
		  }
		}
		var schedulePerformWorkUntilDeadline;
		if ("function" === typeof localSetImmediate)
		  schedulePerformWorkUntilDeadline = function () {
		    localSetImmediate(performWorkUntilDeadline);
		  };
		else if ("undefined" !== typeof MessageChannel) {
		  var channel = new MessageChannel(),
		    port = channel.port2;
		  channel.port1.onmessage = performWorkUntilDeadline;
		  schedulePerformWorkUntilDeadline = function () {
		    port.postMessage(null);
		  };
		} else
		  schedulePerformWorkUntilDeadline = function () {
		    localSetTimeout(performWorkUntilDeadline, 0);
		  };
		function requestHostTimeout(callback, ms) {
		  taskTimeoutID = localSetTimeout(function () {
		    callback(exports.unstable_now());
		  }, ms);
		}
		exports.unstable_IdlePriority = 5;
		exports.unstable_ImmediatePriority = 1;
		exports.unstable_LowPriority = 4;
		exports.unstable_NormalPriority = 3;
		exports.unstable_Profiling = null;
		exports.unstable_UserBlockingPriority = 2;
		exports.unstable_cancelCallback = function (task) {
		  task.callback = null;
		};
		exports.unstable_forceFrameRate = function (fps) {
		  0 > fps || 125 < fps
		    ? console.error(
		        "forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported"
		      )
		    : (frameInterval = 0 < fps ? Math.floor(1e3 / fps) : 5);
		};
		exports.unstable_getCurrentPriorityLevel = function () {
		  return currentPriorityLevel;
		};
		exports.unstable_next = function (eventHandler) {
		  switch (currentPriorityLevel) {
		    case 1:
		    case 2:
		    case 3:
		      var priorityLevel = 3;
		      break;
		    default:
		      priorityLevel = currentPriorityLevel;
		  }
		  var previousPriorityLevel = currentPriorityLevel;
		  currentPriorityLevel = priorityLevel;
		  try {
		    return eventHandler();
		  } finally {
		    currentPriorityLevel = previousPriorityLevel;
		  }
		};
		exports.unstable_requestPaint = function () {
		  needsPaint = true;
		};
		exports.unstable_runWithPriority = function (priorityLevel, eventHandler) {
		  switch (priorityLevel) {
		    case 1:
		    case 2:
		    case 3:
		    case 4:
		    case 5:
		      break;
		    default:
		      priorityLevel = 3;
		  }
		  var previousPriorityLevel = currentPriorityLevel;
		  currentPriorityLevel = priorityLevel;
		  try {
		    return eventHandler();
		  } finally {
		    currentPriorityLevel = previousPriorityLevel;
		  }
		};
		exports.unstable_scheduleCallback = function (
		  priorityLevel,
		  callback,
		  options
		) {
		  var currentTime = exports.unstable_now();
		  "object" === typeof options && null !== options
		    ? ((options = options.delay),
		      (options =
		        "number" === typeof options && 0 < options
		          ? currentTime + options
		          : currentTime))
		    : (options = currentTime);
		  switch (priorityLevel) {
		    case 1:
		      var timeout = -1;
		      break;
		    case 2:
		      timeout = 250;
		      break;
		    case 5:
		      timeout = 1073741823;
		      break;
		    case 4:
		      timeout = 1e4;
		      break;
		    default:
		      timeout = 5e3;
		  }
		  timeout = options + timeout;
		  priorityLevel = {
		    id: taskIdCounter++,
		    callback: callback,
		    priorityLevel: priorityLevel,
		    startTime: options,
		    expirationTime: timeout,
		    sortIndex: -1
		  };
		  options > currentTime
		    ? ((priorityLevel.sortIndex = options),
		      push(timerQueue, priorityLevel),
		      null === peek(taskQueue) &&
		        priorityLevel === peek(timerQueue) &&
		        (isHostTimeoutScheduled
		          ? (localClearTimeout(taskTimeoutID), (taskTimeoutID = -1))
		          : (isHostTimeoutScheduled = true),
		        requestHostTimeout(handleTimeout, options - currentTime)))
		    : ((priorityLevel.sortIndex = timeout),
		      push(taskQueue, priorityLevel),
		      isHostCallbackScheduled ||
		        isPerformingWork ||
		        ((isHostCallbackScheduled = true),
		        isMessageLoopRunning ||
		          ((isMessageLoopRunning = true), schedulePerformWorkUntilDeadline())));
		  return priorityLevel;
		};
		exports.unstable_shouldYield = shouldYieldToHost;
		exports.unstable_wrapCallback = function (callback) {
		  var parentPriorityLevel = currentPriorityLevel;
		  return function () {
		    var previousPriorityLevel = currentPriorityLevel;
		    currentPriorityLevel = parentPriorityLevel;
		    try {
		      return callback.apply(this, arguments);
		    } finally {
		      currentPriorityLevel = previousPriorityLevel;
		    }
		  };
		};
	} (scheduler_production));
	return scheduler_production;
}

var hasRequiredScheduler;

function requireScheduler () {
	if (hasRequiredScheduler) return scheduler.exports;
	hasRequiredScheduler = 1;

	{
	  scheduler.exports = requireScheduler_production();
	}
	return scheduler.exports;
}

var react = {exports: {}};

var react_production = {};

/**
 * @license React
 * react.production.js
 *
 * Copyright (c) Meta Platforms, Inc. and affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

var hasRequiredReact_production;

function requireReact_production () {
	if (hasRequiredReact_production) return react_production;
	hasRequiredReact_production = 1;
	var REACT_ELEMENT_TYPE = Symbol.for("react.transitional.element"),
	  REACT_PORTAL_TYPE = Symbol.for("react.portal"),
	  REACT_FRAGMENT_TYPE = Symbol.for("react.fragment"),
	  REACT_STRICT_MODE_TYPE = Symbol.for("react.strict_mode"),
	  REACT_PROFILER_TYPE = Symbol.for("react.profiler"),
	  REACT_CONSUMER_TYPE = Symbol.for("react.consumer"),
	  REACT_CONTEXT_TYPE = Symbol.for("react.context"),
	  REACT_FORWARD_REF_TYPE = Symbol.for("react.forward_ref"),
	  REACT_SUSPENSE_TYPE = Symbol.for("react.suspense"),
	  REACT_MEMO_TYPE = Symbol.for("react.memo"),
	  REACT_LAZY_TYPE = Symbol.for("react.lazy"),
	  REACT_ACTIVITY_TYPE = Symbol.for("react.activity"),
	  REACT_VIEW_TRANSITION_TYPE = Symbol.for("react.view_transition"),
	  MAYBE_ITERATOR_SYMBOL = Symbol.iterator;
	function getIteratorFn(maybeIterable) {
	  if (null === maybeIterable || "object" !== typeof maybeIterable) return null;
	  maybeIterable =
	    (MAYBE_ITERATOR_SYMBOL && maybeIterable[MAYBE_ITERATOR_SYMBOL]) ||
	    maybeIterable["@@iterator"];
	  return "function" === typeof maybeIterable ? maybeIterable : null;
	}
	var ReactNoopUpdateQueue = {
	    isMounted: function () {
	      return false;
	    },
	    enqueueForceUpdate: function () {},
	    enqueueReplaceState: function () {},
	    enqueueSetState: function () {}
	  },
	  assign = Object.assign,
	  emptyObject = {};
	function Component(props, context, updater) {
	  this.props = props;
	  this.context = context;
	  this.refs = emptyObject;
	  this.updater = updater || ReactNoopUpdateQueue;
	}
	Component.prototype.isReactComponent = {};
	Component.prototype.setState = function (partialState, callback) {
	  if (
	    "object" !== typeof partialState &&
	    "function" !== typeof partialState &&
	    null != partialState
	  )
	    throw Error(
	      "takes an object of state variables to update or a function which returns an object of state variables."
	    );
	  this.updater.enqueueSetState(this, partialState, callback, "setState");
	};
	Component.prototype.forceUpdate = function (callback) {
	  this.updater.enqueueForceUpdate(this, callback, "forceUpdate");
	};
	function ComponentDummy() {}
	ComponentDummy.prototype = Component.prototype;
	function PureComponent(props, context, updater) {
	  this.props = props;
	  this.context = context;
	  this.refs = emptyObject;
	  this.updater = updater || ReactNoopUpdateQueue;
	}
	var pureComponentPrototype = (PureComponent.prototype = new ComponentDummy());
	pureComponentPrototype.constructor = PureComponent;
	assign(pureComponentPrototype, Component.prototype);
	pureComponentPrototype.isPureReactComponent = true;
	var isArrayImpl = Array.isArray;
	function noop() {}
	var ReactSharedInternals = { H: null, A: null, T: null, S: null },
	  hasOwnProperty = Object.prototype.hasOwnProperty;
	function ReactElement(type, key, props) {
	  var refProp = props.ref;
	  return {
	    $$typeof: REACT_ELEMENT_TYPE,
	    type: type,
	    key: key,
	    ref: void 0 !== refProp ? refProp : null,
	    props: props
	  };
	}
	function cloneAndReplaceKey(oldElement, newKey) {
	  return ReactElement(oldElement.type, newKey, oldElement.props);
	}
	function isValidElement(object) {
	  return (
	    "object" === typeof object &&
	    null !== object &&
	    object.$$typeof === REACT_ELEMENT_TYPE
	  );
	}
	function escape(key) {
	  var escaperLookup = { "=": "=0", ":": "=2" };
	  return (
	    "$" +
	    key.replace(/[=:]/g, function (match) {
	      return escaperLookup[match];
	    })
	  );
	}
	var userProvidedKeyEscapeRegex = /\/+/g;
	function getElementKey(element, index) {
	  return "object" === typeof element && null !== element && null != element.key
	    ? escape("" + element.key)
	    : index.toString(36);
	}
	function resolveThenable(thenable) {
	  switch (thenable.status) {
	    case "fulfilled":
	      return thenable.value;
	    case "rejected":
	      throw thenable.reason;
	    default:
	      switch (
	        ("string" === typeof thenable.status
	          ? thenable.then(noop, noop)
	          : ((thenable.status = "pending"),
	            thenable.then(
	              function (fulfilledValue) {
	                "pending" === thenable.status &&
	                  ((thenable.status = "fulfilled"),
	                  (thenable.value = fulfilledValue));
	              },
	              function (error) {
	                "pending" === thenable.status &&
	                  ((thenable.status = "rejected"), (thenable.reason = error));
	              }
	            )),
	        thenable.status)
	      ) {
	        case "fulfilled":
	          return thenable.value;
	        case "rejected":
	          throw thenable.reason;
	      }
	  }
	  throw thenable;
	}
	function mapIntoArray(children, array, escapedPrefix, nameSoFar, callback) {
	  var type = typeof children;
	  if ("undefined" === type || "boolean" === type) children = null;
	  var invokeCallback = false;
	  if (null === children) invokeCallback = true;
	  else
	    switch (type) {
	      case "bigint":
	      case "string":
	      case "number":
	        invokeCallback = true;
	        break;
	      case "object":
	        switch (children.$$typeof) {
	          case REACT_ELEMENT_TYPE:
	          case REACT_PORTAL_TYPE:
	            invokeCallback = true;
	            break;
	          case REACT_LAZY_TYPE:
	            return (
	              (invokeCallback = children._init),
	              mapIntoArray(
	                invokeCallback(children._payload),
	                array,
	                escapedPrefix,
	                nameSoFar,
	                callback
	              )
	            );
	        }
	    }
	  if (invokeCallback)
	    return (
	      (callback = callback(children)),
	      (invokeCallback =
	        "" === nameSoFar ? "." + getElementKey(children, 0) : nameSoFar),
	      isArrayImpl(callback)
	        ? ((escapedPrefix = ""),
	          null != invokeCallback &&
	            (escapedPrefix =
	              invokeCallback.replace(userProvidedKeyEscapeRegex, "$&/") + "/"),
	          mapIntoArray(callback, array, escapedPrefix, "", function (c) {
	            return c;
	          }))
	        : null != callback &&
	          (isValidElement(callback) &&
	            (callback = cloneAndReplaceKey(
	              callback,
	              escapedPrefix +
	                (null == callback.key ||
	                (children && children.key === callback.key)
	                  ? ""
	                  : ("" + callback.key).replace(
	                      userProvidedKeyEscapeRegex,
	                      "$&/"
	                    ) + "/") +
	                invokeCallback
	            )),
	          array.push(callback)),
	      1
	    );
	  invokeCallback = 0;
	  var nextNamePrefix = "" === nameSoFar ? "." : nameSoFar + ":";
	  if (isArrayImpl(children))
	    for (var i = 0; i < children.length; i++)
	      (nameSoFar = children[i]),
	        (type = nextNamePrefix + getElementKey(nameSoFar, i)),
	        (invokeCallback += mapIntoArray(
	          nameSoFar,
	          array,
	          escapedPrefix,
	          type,
	          callback
	        ));
	  else if (((i = getIteratorFn(children)), "function" === typeof i))
	    for (
	      children = i.call(children), i = 0;
	      !(nameSoFar = children.next()).done;

	    )
	      (nameSoFar = nameSoFar.value),
	        (type = nextNamePrefix + getElementKey(nameSoFar, i++)),
	        (invokeCallback += mapIntoArray(
	          nameSoFar,
	          array,
	          escapedPrefix,
	          type,
	          callback
	        ));
	  else if ("object" === type) {
	    if ("function" === typeof children.then)
	      return mapIntoArray(
	        resolveThenable(children),
	        array,
	        escapedPrefix,
	        nameSoFar,
	        callback
	      );
	    array = String(children);
	    throw Error(
	      "Objects are not valid as a React child (found: " +
	        ("[object Object]" === array
	          ? "object with keys {" + Object.keys(children).join(", ") + "}"
	          : array) +
	        "). If you meant to render a collection of children, use an array instead."
	    );
	  }
	  return invokeCallback;
	}
	function mapChildren(children, func, context) {
	  if (null == children) return children;
	  var result = [],
	    count = 0;
	  mapIntoArray(children, result, "", "", function (child) {
	    return func.call(context, child, count++);
	  });
	  return result;
	}
	function lazyInitializer(payload) {
	  if (-1 === payload._status) {
	    var ctor = payload._result,
	      thenable = ctor();
	    thenable.then(
	      function (moduleObject) {
	        if (0 === payload._status || -1 === payload._status)
	          (payload._status = 1),
	            (payload._result = moduleObject),
	            void 0 === thenable.status &&
	              ((thenable.status = "fulfilled"),
	              (thenable.value = moduleObject));
	      },
	      function (error) {
	        if (0 === payload._status || -1 === payload._status)
	          (payload._status = 2),
	            (payload._result = error),
	            void 0 === thenable.status &&
	              ((thenable.status = "rejected"), (thenable.reason = error));
	      }
	    );
	    -1 === payload._status &&
	      ((payload._status = 0), (payload._result = thenable));
	  }
	  if (1 === payload._status) return payload._result.default;
	  throw payload._result;
	}
	var reportGlobalError =
	  "function" === typeof reportError
	    ? reportError
	    : function (error) {
	        if (
	          "object" === typeof window &&
	          "function" === typeof window.ErrorEvent
	        ) {
	          var event = new window.ErrorEvent("error", {
	            bubbles: true,
	            cancelable: true,
	            message:
	              "object" === typeof error &&
	              null !== error &&
	              "string" === typeof error.message
	                ? String(error.message)
	                : String(error),
	            error: error
	          });
	          if (!window.dispatchEvent(event)) return;
	        } else if (
	          "object" === typeof process &&
	          "function" === typeof process.emit
	        ) {
	          process.emit("uncaughtException", error);
	          return;
	        }
	        console.error(error);
	      };
	function startTransition(scope) {
	  var prevTransition = ReactSharedInternals.T,
	    currentTransition = {};
	  currentTransition.types =
	    null !== prevTransition ? prevTransition.types : null;
	  ReactSharedInternals.T = currentTransition;
	  try {
	    var returnValue = scope(),
	      onStartTransitionFinish = ReactSharedInternals.S;
	    null !== onStartTransitionFinish &&
	      onStartTransitionFinish(currentTransition, returnValue);
	    "object" === typeof returnValue &&
	      null !== returnValue &&
	      "function" === typeof returnValue.then &&
	      returnValue.then(noop, reportGlobalError);
	  } catch (error) {
	    reportGlobalError(error);
	  } finally {
	    null !== prevTransition &&
	      null !== currentTransition.types &&
	      (prevTransition.types = currentTransition.types),
	      (ReactSharedInternals.T = prevTransition);
	  }
	}
	function addTransitionType(type) {
	  var transition = ReactSharedInternals.T;
	  if (null !== transition) {
	    var transitionTypes = transition.types;
	    null === transitionTypes
	      ? (transition.types = [type])
	      : -1 === transitionTypes.indexOf(type) && transitionTypes.push(type);
	  } else startTransition(addTransitionType.bind(null, type));
	}
	var Children = {
	  map: mapChildren,
	  forEach: function (children, forEachFunc, forEachContext) {
	    mapChildren(
	      children,
	      function () {
	        forEachFunc.apply(this, arguments);
	      },
	      forEachContext
	    );
	  },
	  count: function (children) {
	    var n = 0;
	    mapChildren(children, function () {
	      n++;
	    });
	    return n;
	  },
	  toArray: function (children) {
	    return (
	      mapChildren(children, function (child) {
	        return child;
	      }) || []
	    );
	  },
	  only: function (children) {
	    if (!isValidElement(children))
	      throw Error(
	        "React.Children.only expected to receive a single React element child."
	      );
	    return children;
	  }
	};
	react_production.Activity = REACT_ACTIVITY_TYPE;
	react_production.Children = Children;
	react_production.Component = Component;
	react_production.Fragment = REACT_FRAGMENT_TYPE;
	react_production.Profiler = REACT_PROFILER_TYPE;
	react_production.PureComponent = PureComponent;
	react_production.StrictMode = REACT_STRICT_MODE_TYPE;
	react_production.Suspense = REACT_SUSPENSE_TYPE;
	react_production.ViewTransition = REACT_VIEW_TRANSITION_TYPE;
	react_production.__CLIENT_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE =
	  ReactSharedInternals;
	react_production.__COMPILER_RUNTIME = {
	  __proto__: null,
	  c: function (size) {
	    return ReactSharedInternals.H.useMemoCache(size);
	  }
	};
	react_production.addTransitionType = addTransitionType;
	react_production.cache = function (fn) {
	  return function () {
	    return fn.apply(null, arguments);
	  };
	};
	react_production.cacheSignal = function () {
	  return null;
	};
	react_production.cloneElement = function (element, config, children) {
	  if (null === element || void 0 === element)
	    throw Error(
	      "The argument must be a React element, but you passed " + element + "."
	    );
	  var props = assign({}, element.props),
	    key = element.key;
	  if (null != config)
	    for (propName in (void 0 !== config.key && (key = "" + config.key), config))
	      !hasOwnProperty.call(config, propName) ||
	        "key" === propName ||
	        "__self" === propName ||
	        "__source" === propName ||
	        ("ref" === propName && void 0 === config.ref) ||
	        (props[propName] = config[propName]);
	  var propName = arguments.length - 2;
	  if (1 === propName) props.children = children;
	  else if (1 < propName) {
	    for (var childArray = Array(propName), i = 0; i < propName; i++)
	      childArray[i] = arguments[i + 2];
	    props.children = childArray;
	  }
	  return ReactElement(element.type, key, props);
	};
	react_production.createContext = function (defaultValue) {
	  defaultValue = {
	    $$typeof: REACT_CONTEXT_TYPE,
	    _currentValue: defaultValue,
	    _currentValue2: defaultValue,
	    _threadCount: 0,
	    Provider: null,
	    Consumer: null
	  };
	  defaultValue.Provider = defaultValue;
	  defaultValue.Consumer = {
	    $$typeof: REACT_CONSUMER_TYPE,
	    _context: defaultValue
	  };
	  return defaultValue;
	};
	react_production.createElement = function (type, config, children) {
	  var propName,
	    props = {},
	    key = null;
	  if (null != config)
	    for (propName in (void 0 !== config.key && (key = "" + config.key), config))
	      hasOwnProperty.call(config, propName) &&
	        "key" !== propName &&
	        "__self" !== propName &&
	        "__source" !== propName &&
	        (props[propName] = config[propName]);
	  var childrenLength = arguments.length - 2;
	  if (1 === childrenLength) props.children = children;
	  else if (1 < childrenLength) {
	    for (var childArray = Array(childrenLength), i = 0; i < childrenLength; i++)
	      childArray[i] = arguments[i + 2];
	    props.children = childArray;
	  }
	  if (type && type.defaultProps)
	    for (propName in ((childrenLength = type.defaultProps), childrenLength))
	      void 0 === props[propName] &&
	        (props[propName] = childrenLength[propName]);
	  return ReactElement(type, key, props);
	};
	react_production.createRef = function () {
	  return { current: null };
	};
	react_production.forwardRef = function (render) {
	  return { $$typeof: REACT_FORWARD_REF_TYPE, render: render };
	};
	react_production.isValidElement = isValidElement;
	react_production.lazy = function (ctor) {
	  return {
	    $$typeof: REACT_LAZY_TYPE,
	    _payload: { _status: -1, _result: ctor },
	    _init: lazyInitializer
	  };
	};
	react_production.memo = function (type, compare) {
	  return {
	    $$typeof: REACT_MEMO_TYPE,
	    type: type,
	    compare: void 0 === compare ? null : compare
	  };
	};
	react_production.startTransition = startTransition;
	react_production.unstable_useCacheRefresh = function () {
	  return ReactSharedInternals.H.useCacheRefresh();
	};
	react_production.use = function (usable) {
	  return ReactSharedInternals.H.use(usable);
	};
	react_production.useActionState = function (action, initialState, permalink) {
	  return ReactSharedInternals.H.useActionState(action, initialState, permalink);
	};
	react_production.useCallback = function (callback, deps) {
	  return ReactSharedInternals.H.useCallback(callback, deps);
	};
	react_production.useContext = function (Context) {
	  return ReactSharedInternals.H.useContext(Context);
	};
	react_production.useDebugValue = function () {};
	react_production.useDeferredValue = function (value, initialValue) {
	  return ReactSharedInternals.H.useDeferredValue(value, initialValue);
	};
	react_production.useEffect = function (create, deps) {
	  return ReactSharedInternals.H.useEffect(create, deps);
	};
	react_production.useEffectEvent = function (callback) {
	  return ReactSharedInternals.H.useEffectEvent(callback);
	};
	react_production.useId = function () {
	  return ReactSharedInternals.H.useId();
	};
	react_production.useImperativeHandle = function (ref, create, deps) {
	  return ReactSharedInternals.H.useImperativeHandle(ref, create, deps);
	};
	react_production.useInsertionEffect = function (create, deps) {
	  return ReactSharedInternals.H.useInsertionEffect(create, deps);
	};
	react_production.useLayoutEffect = function (create, deps) {
	  return ReactSharedInternals.H.useLayoutEffect(create, deps);
	};
	react_production.useMemo = function (create, deps) {
	  return ReactSharedInternals.H.useMemo(create, deps);
	};
	react_production.useOptimistic = function (passthrough, reducer) {
	  return ReactSharedInternals.H.useOptimistic(passthrough, reducer);
	};
	react_production.useReducer = function (reducer, initialArg, init) {
	  return ReactSharedInternals.H.useReducer(reducer, initialArg, init);
	};
	react_production.useRef = function (initialValue) {
	  return ReactSharedInternals.H.useRef(initialValue);
	};
	react_production.useState = function (initialState) {
	  return ReactSharedInternals.H.useState(initialState);
	};
	react_production.useSyncExternalStore = function (
	  subscribe,
	  getSnapshot,
	  getServerSnapshot
	) {
	  return ReactSharedInternals.H.useSyncExternalStore(
	    subscribe,
	    getSnapshot,
	    getServerSnapshot
	  );
	};
	react_production.useTransition = function () {
	  return ReactSharedInternals.H.useTransition();
	};
	react_production.version = "19.3.1";
	return react_production;
}

var hasRequiredReact;

function requireReact () {
	if (hasRequiredReact) return react.exports;
	hasRequiredReact = 1;

	{
	  react.exports = requireReact_production();
	}
	return react.exports;
}

var reactDom = {exports: {}};

var reactDom_production = {};

/**
 * @license React
 * react-dom.production.js
 *
 * Copyright (c) Meta Platforms, Inc. and affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

var hasRequiredReactDom_production;

function requireReactDom_production () {
	if (hasRequiredReactDom_production) return reactDom_production;
	hasRequiredReactDom_production = 1;
	var React = requireReact();
	function formatProdErrorMessage(code) {
	  var url = "https://react.dev/errors/" + code;
	  if (1 < arguments.length) {
	    url += "?args[]=" + encodeURIComponent(arguments[1]);
	    for (var i = 2; i < arguments.length; i++)
	      url += "&args[]=" + encodeURIComponent(arguments[i]);
	  }
	  return (
	    "Minified React error #" +
	    code +
	    "; visit " +
	    url +
	    " for the full message or use the non-minified dev environment for full errors and additional helpful warnings."
	  );
	}
	function noop() {}
	var Internals = {
	    d: {
	      f: noop,
	      r: function () {
	        throw Error(formatProdErrorMessage(522));
	      },
	      D: noop,
	      C: noop,
	      L: noop,
	      m: noop,
	      X: noop,
	      S: noop,
	      M: noop
	    },
	    p: 0,
	    findDOMNode: null
	  },
	  REACT_PORTAL_TYPE = Symbol.for("react.portal"),
	  REACT_RECOVERABLE_TYPE = Symbol.for("react.recoverable"),
	  REACT_OPTIMISTIC_KEY = Symbol.for("react.optimistic_key");
	function createPortal$1(children, containerInfo, implementation) {
	  var key =
	    3 < arguments.length && void 0 !== arguments[3] ? arguments[3] : null;
	  return {
	    $$typeof: REACT_PORTAL_TYPE,
	    key:
	      null == key
	        ? null
	        : key === REACT_OPTIMISTIC_KEY
	          ? REACT_OPTIMISTIC_KEY
	          : "" + key,
	    children: children,
	    containerInfo: containerInfo,
	    implementation: implementation
	  };
	}
	var ReactSharedInternals =
	  React.__CLIENT_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE;
	function getCrossOriginStringAs(as, input) {
	  if ("font" === as) return "";
	  if ("string" === typeof input)
	    return "use-credentials" === input ? input : "";
	}
	reactDom_production.__DOM_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE =
	  Internals;
	reactDom_production.browser = function (reason) {
	  return { $$typeof: REACT_RECOVERABLE_TYPE, _reason: reason };
	};
	reactDom_production.createPortal = function (children, container) {
	  var key =
	    2 < arguments.length && void 0 !== arguments[2] ? arguments[2] : null;
	  if (
	    !container ||
	    (1 !== container.nodeType &&
	      9 !== container.nodeType &&
	      11 !== container.nodeType)
	  )
	    throw Error(formatProdErrorMessage(299));
	  return createPortal$1(children, container, null, key);
	};
	reactDom_production.flushSync = function (fn) {
	  var previousTransition = ReactSharedInternals.T,
	    previousUpdatePriority = Internals.p;
	  try {
	    if (((ReactSharedInternals.T = null), (Internals.p = 2), fn)) return fn();
	  } finally {
	    (ReactSharedInternals.T = previousTransition),
	      (Internals.p = previousUpdatePriority),
	      Internals.d.f();
	  }
	};
	reactDom_production.preconnect = function (href, options) {
	  "string" === typeof href &&
	    (options
	      ? ((options = options.crossOrigin),
	        (options =
	          "string" === typeof options
	            ? "use-credentials" === options
	              ? options
	              : ""
	            : void 0))
	      : (options = null),
	    Internals.d.C(href, options));
	};
	reactDom_production.prefetchDNS = function (href) {
	  "string" === typeof href && Internals.d.D(href);
	};
	reactDom_production.preinit = function (href, options) {
	  if ("string" === typeof href && options && "string" === typeof options.as) {
	    var as = options.as,
	      crossOrigin = getCrossOriginStringAs(as, options.crossOrigin),
	      integrity =
	        "string" === typeof options.integrity ? options.integrity : void 0,
	      fetchPriority =
	        "string" === typeof options.fetchPriority
	          ? options.fetchPriority
	          : void 0;
	    "style" === as
	      ? Internals.d.S(
	          href,
	          "string" === typeof options.precedence ? options.precedence : void 0,
	          {
	            crossOrigin: crossOrigin,
	            integrity: integrity,
	            fetchPriority: fetchPriority
	          }
	        )
	      : "script" === as &&
	        Internals.d.X(href, {
	          crossOrigin: crossOrigin,
	          integrity: integrity,
	          fetchPriority: fetchPriority,
	          nonce: "string" === typeof options.nonce ? options.nonce : void 0
	        });
	  }
	};
	reactDom_production.preinitModule = function (href, options) {
	  if ("string" === typeof href)
	    if ("object" === typeof options && null !== options) {
	      if (null == options.as || "script" === options.as) {
	        var crossOrigin = getCrossOriginStringAs(
	          options.as,
	          options.crossOrigin
	        );
	        Internals.d.M(href, {
	          crossOrigin: crossOrigin,
	          integrity:
	            "string" === typeof options.integrity ? options.integrity : void 0,
	          nonce: "string" === typeof options.nonce ? options.nonce : void 0,
	          fetchPriority:
	            "string" === typeof options.fetchPriority
	              ? options.fetchPriority
	              : void 0
	        });
	      }
	    } else null == options && Internals.d.M(href);
	};
	reactDom_production.preload = function (href, options) {
	  if (
	    "string" === typeof href &&
	    "object" === typeof options &&
	    null !== options &&
	    "string" === typeof options.as
	  ) {
	    var as = options.as,
	      crossOrigin = getCrossOriginStringAs(as, options.crossOrigin);
	    Internals.d.L(href, as, {
	      crossOrigin: crossOrigin,
	      integrity:
	        "string" === typeof options.integrity ? options.integrity : void 0,
	      nonce: "string" === typeof options.nonce ? options.nonce : void 0,
	      type: "string" === typeof options.type ? options.type : void 0,
	      fetchPriority:
	        "string" === typeof options.fetchPriority
	          ? options.fetchPriority
	          : void 0,
	      referrerPolicy:
	        "string" === typeof options.referrerPolicy
	          ? options.referrerPolicy
	          : void 0,
	      imageSrcSet:
	        "string" === typeof options.imageSrcSet ? options.imageSrcSet : void 0,
	      imageSizes:
	        "string" === typeof options.imageSizes ? options.imageSizes : void 0,
	      media: "string" === typeof options.media ? options.media : void 0
	    });
	  }
	};
	reactDom_production.preloadModule = function (href, options) {
	  if ("string" === typeof href)
	    if (options) {
	      var crossOrigin = getCrossOriginStringAs(options.as, options.crossOrigin);
	      Internals.d.m(href, {
	        as:
	          "string" === typeof options.as && "script" !== options.as
	            ? options.as
	            : void 0,
	        crossOrigin: crossOrigin,
	        integrity:
	          "string" === typeof options.integrity ? options.integrity : void 0,
	        nonce: "string" === typeof options.nonce ? options.nonce : void 0,
	        fetchPriority:
	          "string" === typeof options.fetchPriority
	            ? options.fetchPriority
	            : void 0
	      });
	    } else Internals.d.m(href);
	};
	reactDom_production.requestFormReset = function (form) {
	  Internals.d.r(form);
	};
	reactDom_production.unstable_batchedUpdates = function (fn, a) {
	  return fn(a);
	};
	reactDom_production.useFormState = function (action, initialState, permalink) {
	  return ReactSharedInternals.H.useFormState(action, initialState, permalink);
	};
	reactDom_production.useFormStatus = function () {
	  return ReactSharedInternals.H.useHostTransitionStatus();
	};
	reactDom_production.version = "19.3.1";
	return reactDom_production;
}

var hasRequiredReactDom;

function requireReactDom () {
	if (hasRequiredReactDom) return reactDom.exports;
	hasRequiredReactDom = 1;

	function checkDCE() {
	  /* global __REACT_DEVTOOLS_GLOBAL_HOOK__ */
	  if (
	    typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ === 'undefined' ||
	    typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE !== 'function'
	  ) {
	    return;
	  }
	  try {
	    // Verify that the code above has been dead code eliminated (DCE'd).
	    __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(checkDCE);
	  } catch (err) {
	    // DevTools shouldn't crash React, no matter what.
	    // We should still report in case we break this code.
	    console.error(err);
	  }
	}

	{
	  // DCE check should happen before ReactDOM bundle executes so that
	  // DevTools can report bad minification during injection.
	  checkDCE();
	  reactDom.exports = requireReactDom_production();
	}
	return reactDom.exports;
}

/**
 * @license React
 * react-dom-client.production.js
 *
 * Copyright (c) Meta Platforms, Inc. and affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

var hasRequiredReactDomClient_production;

function requireReactDomClient_production () {
	if (hasRequiredReactDomClient_production) return reactDomClient_production;
	hasRequiredReactDomClient_production = 1;
	var Scheduler = requireScheduler(),
	  React = requireReact(),
	  ReactDOM = requireReactDom();
	function formatProdErrorMessage(code) {
	  var url = "https://react.dev/errors/" + code;
	  if (1 < arguments.length) {
	    url += "?args[]=" + encodeURIComponent(arguments[1]);
	    for (var i = 2; i < arguments.length; i++)
	      url += "&args[]=" + encodeURIComponent(arguments[i]);
	  }
	  return (
	    "Minified React error #" +
	    code +
	    "; visit " +
	    url +
	    " for the full message or use the non-minified dev environment for full errors and additional helpful warnings."
	  );
	}
	function isValidContainer(node) {
	  return !(
	    !node ||
	    (1 !== node.nodeType && 9 !== node.nodeType && 11 !== node.nodeType)
	  );
	}
	function getNearestMountedFiber(fiber) {
	  for (var node = fiber, nextNode = node; nextNode && !nextNode.alternate; )
	    (node = nextNode),
	      0 !== (node.flags & 4098) && (fiber = node.return),
	      (nextNode = node.return);
	  for (; node.return; ) node = node.return;
	  return 3 === node.tag ? fiber : null;
	}
	function getSuspenseInstanceFromFiber(fiber) {
	  if (13 === fiber.tag) {
	    var suspenseState = fiber.memoizedState;
	    null === suspenseState &&
	      ((fiber = fiber.alternate),
	      null !== fiber && (suspenseState = fiber.memoizedState));
	    if (null !== suspenseState) return suspenseState.dehydrated;
	  }
	  return null;
	}
	function getActivityInstanceFromFiber(fiber) {
	  if (31 === fiber.tag) {
	    var activityState = fiber.memoizedState;
	    null === activityState &&
	      ((fiber = fiber.alternate),
	      null !== fiber && (activityState = fiber.memoizedState));
	    if (null !== activityState) return activityState.dehydrated;
	  }
	  return null;
	}
	function assertIsMounted(fiber) {
	  if (getNearestMountedFiber(fiber) !== fiber)
	    throw Error(formatProdErrorMessage(188));
	}
	function findCurrentFiberUsingSlowPath(fiber) {
	  var alternate = fiber.alternate;
	  if (!alternate) {
	    alternate = getNearestMountedFiber(fiber);
	    if (null === alternate) throw Error(formatProdErrorMessage(188));
	    return alternate !== fiber ? null : fiber;
	  }
	  for (var a = fiber, b = alternate; ; ) {
	    var parentA = a.return;
	    if (null === parentA) break;
	    var parentB = parentA.alternate;
	    if (null === parentB) {
	      b = parentA.return;
	      if (null !== b) {
	        a = b;
	        continue;
	      }
	      break;
	    }
	    if (parentA.child === parentB.child) {
	      for (parentB = parentA.child; parentB; ) {
	        if (parentB === a) return assertIsMounted(parentA), fiber;
	        if (parentB === b) return assertIsMounted(parentA), alternate;
	        parentB = parentB.sibling;
	      }
	      throw Error(formatProdErrorMessage(188));
	    }
	    if (a.return !== b.return) (a = parentA), (b = parentB);
	    else {
	      for (var didFindChild = false, child$0 = parentA.child; child$0; ) {
	        if (child$0 === a) {
	          didFindChild = true;
	          a = parentA;
	          b = parentB;
	          break;
	        }
	        if (child$0 === b) {
	          didFindChild = true;
	          b = parentA;
	          a = parentB;
	          break;
	        }
	        child$0 = child$0.sibling;
	      }
	      if (!didFindChild) {
	        for (child$0 = parentB.child; child$0; ) {
	          if (child$0 === a) {
	            didFindChild = true;
	            a = parentB;
	            b = parentA;
	            break;
	          }
	          if (child$0 === b) {
	            didFindChild = true;
	            b = parentB;
	            a = parentA;
	            break;
	          }
	          child$0 = child$0.sibling;
	        }
	        if (!didFindChild) throw Error(formatProdErrorMessage(189));
	      }
	    }
	    if (a.alternate !== b) throw Error(formatProdErrorMessage(190));
	  }
	  if (3 !== a.tag) throw Error(formatProdErrorMessage(188));
	  return a.stateNode.current === a ? fiber : alternate;
	}
	function findCurrentHostFiberImpl(node) {
	  var tag = node.tag;
	  if (5 === tag || 26 === tag || 27 === tag || 6 === tag) return node;
	  for (node = node.child; null !== node; ) {
	    tag = findCurrentHostFiberImpl(node);
	    if (null !== tag) return tag;
	    node = node.sibling;
	  }
	  return null;
	}
	function traverseVisibleInstancesAndTextInstances(
	  child,
	  searchWithinHosts,
	  fn,
	  a,
	  b,
	  c
	) {
	  for (; null !== child; ) {
	    if (
	      ((5 === child.tag || 27 === child.tag || 6 === child.tag) &&
	        fn(child, a, b, c)) ||
	      ((22 !== child.tag || null === child.memoizedState) &&
	        (searchWithinHosts || (5 !== child.tag && 27 !== child.tag)) &&
	        traverseVisibleInstancesAndTextInstances(
	          child.child,
	          searchWithinHosts,
	          fn,
	          a,
	          b,
	          c
	        ))
	    )
	      return true;
	    child = child.sibling;
	  }
	  return false;
	}
	function getFragmentParentInstanceOrContainerFiber(fiber) {
	  for (fiber = fiber.return; null !== fiber; ) {
	    if (3 === fiber.tag || 5 === fiber.tag || 27 === fiber.tag) return fiber;
	    fiber = fiber.return;
	  }
	  return null;
	}
	function fiberIsPortaledIntoHost(fiber) {
	  var foundPortalParent = false;
	  for (fiber = fiber.return; null !== fiber; ) {
	    4 === fiber.tag && (foundPortalParent = true);
	    if (3 === fiber.tag || 5 === fiber.tag || 27 === fiber.tag) break;
	    fiber = fiber.return;
	  }
	  return foundPortalParent;
	}
	function getFragmentInstanceOrTextInstanceSiblings(fiber) {
	  var result = [null, null],
	    parentHostFiber = getFragmentParentInstanceOrContainerFiber(fiber);
	  if (null === parentHostFiber) return result;
	  findFragmentInstanceOrTextInstanceSiblings(
	    result,
	    fiber,
	    parentHostFiber.child,
	    { foundSelf: false }
	  );
	  return result;
	}
	function findFragmentInstanceOrTextInstanceSiblings(
	  result,
	  self,
	  child,
	  state
	) {
	  for (; null !== child; ) {
	    if (child === self) state.foundSelf = true;
	    else if (5 === child.tag || 27 === child.tag || 6 === child.tag) {
	      if (state.foundSelf) return (result[1] = child), true;
	      result[0] = child;
	    } else if (
	      (22 !== child.tag || null === child.memoizedState) &&
	      findFragmentInstanceOrTextInstanceSiblings(
	        result,
	        self,
	        child.child,
	        state
	      )
	    )
	      return true;
	    child = child.sibling;
	  }
	  return false;
	}
	function getInstanceFromHostFiber(fiber) {
	  switch (fiber.tag) {
	    case 5:
	    case 27:
	    case 6:
	      return fiber.stateNode;
	    case 3:
	      return fiber.stateNode.containerInfo;
	    default:
	      throw Error(formatProdErrorMessage(559));
	  }
	}
	var searchTarget = null,
	  searchBoundary = null;
	function isFiberPrecedingCheck(child, target, boundary) {
	  return child === boundary
	    ? true
	    : child === target
	      ? ((searchTarget = child), true)
	      : false;
	}
	function isFiberFollowingCheck(child, target, boundary) {
	  return child === boundary
	    ? ((searchBoundary = child), false)
	    : child === target
	      ? (null !== searchBoundary && (searchTarget = child), true)
	      : false;
	}
	function getParentForFragmentAncestors(inst) {
	  if (null === inst) return null;
	  do inst = null === inst ? null : inst.return;
	  while (inst && 5 !== inst.tag && 27 !== inst.tag && 3 !== inst.tag);
	  return inst ? inst : null;
	}
	function getLowestCommonAncestor(instA, instB, getParent) {
	  for (var depthA = 0, tempA = instA; tempA; tempA = getParent(tempA)) depthA++;
	  tempA = 0;
	  for (var tempB = instB; tempB; tempB = getParent(tempB)) tempA++;
	  for (; 0 < depthA - tempA; ) (instA = getParent(instA)), depthA--;
	  for (; 0 < tempA - depthA; ) (instB = getParent(instB)), tempA--;
	  for (; depthA--; ) {
	    if (instA === instB || (null !== instB && instA === instB.alternate))
	      return instA;
	    instA = getParent(instA);
	    instB = getParent(instB);
	  }
	  return null;
	}
	var assign = Object.assign,
	  REACT_LEGACY_ELEMENT_TYPE = Symbol.for("react.element"),
	  REACT_ELEMENT_TYPE = Symbol.for("react.transitional.element"),
	  REACT_PORTAL_TYPE = Symbol.for("react.portal"),
	  REACT_FRAGMENT_TYPE = Symbol.for("react.fragment"),
	  REACT_STRICT_MODE_TYPE = Symbol.for("react.strict_mode"),
	  REACT_PROFILER_TYPE = Symbol.for("react.profiler"),
	  REACT_CONSUMER_TYPE = Symbol.for("react.consumer"),
	  REACT_CONTEXT_TYPE = Symbol.for("react.context"),
	  REACT_FORWARD_REF_TYPE = Symbol.for("react.forward_ref"),
	  REACT_SUSPENSE_TYPE = Symbol.for("react.suspense"),
	  REACT_SUSPENSE_LIST_TYPE = Symbol.for("react.suspense_list"),
	  REACT_MEMO_TYPE = Symbol.for("react.memo"),
	  REACT_LAZY_TYPE = Symbol.for("react.lazy");
	var REACT_ACTIVITY_TYPE = Symbol.for("react.activity"),
	  REACT_LEGACY_HIDDEN_TYPE = Symbol.for("react.legacy_hidden");
	var REACT_MEMO_CACHE_SENTINEL = Symbol.for("react.memo_cache_sentinel"),
	  REACT_VIEW_TRANSITION_TYPE = Symbol.for("react.view_transition"),
	  REACT_RECOVERABLE_TYPE = Symbol.for("react.recoverable"),
	  MAYBE_ITERATOR_SYMBOL = Symbol.iterator;
	function getIteratorFn(maybeIterable) {
	  if (null === maybeIterable || "object" !== typeof maybeIterable) return null;
	  maybeIterable =
	    (MAYBE_ITERATOR_SYMBOL && maybeIterable[MAYBE_ITERATOR_SYMBOL]) ||
	    maybeIterable["@@iterator"];
	  return "function" === typeof maybeIterable ? maybeIterable : null;
	}
	var REACT_CLIENT_REFERENCE = Symbol.for("react.client.reference");
	function getComponentNameFromType(type) {
	  if (null == type) return null;
	  if ("function" === typeof type)
	    return type.$$typeof === REACT_CLIENT_REFERENCE
	      ? null
	      : type.displayName || type.name || null;
	  if ("string" === typeof type) return type;
	  switch (type) {
	    case REACT_FRAGMENT_TYPE:
	      return "Fragment";
	    case REACT_PROFILER_TYPE:
	      return "Profiler";
	    case REACT_STRICT_MODE_TYPE:
	      return "StrictMode";
	    case REACT_SUSPENSE_TYPE:
	      return "Suspense";
	    case REACT_SUSPENSE_LIST_TYPE:
	      return "SuspenseList";
	    case REACT_ACTIVITY_TYPE:
	      return "Activity";
	    case REACT_VIEW_TRANSITION_TYPE:
	      return "ViewTransition";
	  }
	  if ("object" === typeof type)
	    switch (type.$$typeof) {
	      case REACT_PORTAL_TYPE:
	        return "Portal";
	      case REACT_CONTEXT_TYPE:
	        return type.displayName || "Context";
	      case REACT_CONSUMER_TYPE:
	        return (type._context.displayName || "Context") + ".Consumer";
	      case REACT_FORWARD_REF_TYPE:
	        var innerType = type.render;
	        type = type.displayName;
	        type ||
	          ((type = innerType.displayName || innerType.name || ""),
	          (type = "" !== type ? "ForwardRef(" + type + ")" : "ForwardRef"));
	        return type;
	      case REACT_MEMO_TYPE:
	        return (
	          (innerType = type.displayName || null),
	          null !== innerType
	            ? innerType
	            : getComponentNameFromType(type.type) || "Memo"
	        );
	      case REACT_LAZY_TYPE:
	        innerType = type._payload;
	        type = type._init;
	        try {
	          return getComponentNameFromType(type(innerType));
	        } catch (x) {}
	    }
	  return null;
	}
	var isArrayImpl = Array.isArray,
	  ReactSharedInternals =
	    React.__CLIENT_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE,
	  ReactDOMSharedInternals =
	    ReactDOM.__DOM_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE,
	  sharedNotPendingObject = {
	    pending: false,
	    data: null,
	    method: null,
	    action: null
	  },
	  valueStack = [],
	  index = -1;
	function createCursor(defaultValue) {
	  return { current: defaultValue };
	}
	function pop(cursor) {
	  0 > index ||
	    ((cursor.current = valueStack[index]), (valueStack[index] = null), index--);
	}
	function push(cursor, value) {
	  index++;
	  valueStack[index] = cursor.current;
	  cursor.current = value;
	}
	var contextStackCursor = createCursor(null),
	  contextFiberStackCursor = createCursor(null),
	  rootInstanceStackCursor = createCursor(null),
	  hostTransitionProviderCursor = createCursor(null);
	function pushHostContainer(fiber, nextRootInstance) {
	  push(rootInstanceStackCursor, nextRootInstance);
	  push(contextFiberStackCursor, fiber);
	  push(contextStackCursor, null);
	  switch (nextRootInstance.nodeType) {
	    case 9:
	    case 11:
	      fiber = (fiber = nextRootInstance.documentElement)
	        ? (fiber = fiber.namespaceURI)
	          ? getOwnHostContext(fiber)
	          : 0
	        : 0;
	      break;
	    default:
	      if (
	        ((fiber = nextRootInstance.tagName),
	        (nextRootInstance = nextRootInstance.namespaceURI))
	      )
	        (nextRootInstance = getOwnHostContext(nextRootInstance)),
	          (fiber = getChildHostContextProd(nextRootInstance, fiber));
	      else
	        switch (fiber) {
	          case "svg":
	            fiber = 1;
	            break;
	          case "math":
	            fiber = 2;
	            break;
	          default:
	            fiber = 0;
	        }
	  }
	  pop(contextStackCursor);
	  push(contextStackCursor, fiber);
	}
	function popHostContainer() {
	  pop(contextStackCursor);
	  pop(contextFiberStackCursor);
	  pop(rootInstanceStackCursor);
	}
	function pushHostContext(fiber) {
	  var stateHook = fiber.memoizedState;
	  null !== stateHook &&
	    ((HostTransitionContext._currentValue = stateHook.memoizedState),
	    push(hostTransitionProviderCursor, fiber));
	  stateHook = contextStackCursor.current;
	  var JSCompiler_inline_result = getChildHostContextProd(stateHook, fiber.type);
	  stateHook !== JSCompiler_inline_result &&
	    (push(contextFiberStackCursor, fiber),
	    push(contextStackCursor, JSCompiler_inline_result));
	}
	function popHostContext(fiber) {
	  contextFiberStackCursor.current === fiber &&
	    (pop(contextStackCursor), pop(contextFiberStackCursor));
	  hostTransitionProviderCursor.current === fiber &&
	    (pop(hostTransitionProviderCursor),
	    (HostTransitionContext._currentValue = sharedNotPendingObject));
	}
	var prefix, suffix;
	function describeBuiltInComponentFrame(name) {
	  if (void 0 === prefix)
	    try {
	      throw Error();
	    } catch (x) {
	      var match = x.stack.trim().match(/\n( *(at )?)/);
	      prefix = (match && match[1]) || "";
	      suffix =
	        -1 < x.stack.indexOf("\n    at")
	          ? " (<anonymous>)"
	          : -1 < x.stack.indexOf("@")
	            ? "@unknown:0:0"
	            : "";
	    }
	  return "\n" + prefix + name + suffix;
	}
	var reentry = false;
	function describeNativeComponentFrame(fn, construct) {
	  if (!fn || reentry) return "";
	  reentry = true;
	  var previousPrepareStackTrace = Error.prepareStackTrace;
	  Error.prepareStackTrace = void 0;
	  try {
	    var RunInRootFrame = {
	      DetermineComponentFrameRoot: function () {
	        try {
	          if (construct) {
	            var Fake = function () {
	              throw Error();
	            };
	            Object.defineProperty(Fake.prototype, "props", {
	              set: function () {
	                throw Error();
	              }
	            });
	            if ("object" === typeof Reflect && Reflect.construct) {
	              try {
	                Reflect.construct(Fake, []);
	              } catch (x) {
	                var control = x;
	              }
	              Reflect.construct(fn, [], Fake);
	            } else {
	              try {
	                Fake.call();
	              } catch (x$1) {
	                control = x$1;
	              }
	              Fake = !1;
	              try {
	                var prevProps = Object.getOwnPropertyDescriptor(
	                  fn.prototype,
	                  "props"
	                );
	                Object.defineProperty(fn.prototype, "props", {
	                  configurable: !0,
	                  set: function () {
	                    throw Error();
	                  }
	                });
	                Fake = !0;
	                new fn();
	              } finally {
	                Fake &&
	                  (void 0 !== prevProps
	                    ? Object.defineProperty(fn.prototype, "props", prevProps)
	                    : delete fn.prototype.props);
	              }
	            }
	          } else {
	            try {
	              throw Error();
	            } catch (x$2) {
	              control = x$2;
	            }
	            (Fake = fn()) &&
	              "function" === typeof Fake.catch &&
	              Fake.catch(function () {});
	          }
	        } catch (sample) {
	          if (sample && control && "string" === typeof sample.stack)
	            return [sample.stack, control.stack];
	        }
	        return [null, null];
	      }
	    };
	    RunInRootFrame.DetermineComponentFrameRoot.displayName =
	      "DetermineComponentFrameRoot";
	    var namePropDescriptor = Object.getOwnPropertyDescriptor(
	      RunInRootFrame.DetermineComponentFrameRoot,
	      "name"
	    );
	    namePropDescriptor &&
	      namePropDescriptor.configurable &&
	      Object.defineProperty(
	        RunInRootFrame.DetermineComponentFrameRoot,
	        "name",
	        { value: "DetermineComponentFrameRoot" }
	      );
	    var _RunInRootFrame$Deter = RunInRootFrame.DetermineComponentFrameRoot(),
	      sampleStack = _RunInRootFrame$Deter[0],
	      controlStack = _RunInRootFrame$Deter[1];
	    if (sampleStack && controlStack) {
	      var sampleLines = sampleStack.split("\n"),
	        controlLines = controlStack.split("\n");
	      for (
	        namePropDescriptor = RunInRootFrame = 0;
	        RunInRootFrame < sampleLines.length &&
	        !sampleLines[RunInRootFrame].includes("DetermineComponentFrameRoot");

	      )
	        RunInRootFrame++;
	      for (
	        ;
	        namePropDescriptor < controlLines.length &&
	        !controlLines[namePropDescriptor].includes(
	          "DetermineComponentFrameRoot"
	        );

	      )
	        namePropDescriptor++;
	      if (
	        RunInRootFrame === sampleLines.length ||
	        namePropDescriptor === controlLines.length
	      )
	        for (
	          RunInRootFrame = sampleLines.length - 1,
	            namePropDescriptor = controlLines.length - 1;
	          1 <= RunInRootFrame &&
	          0 <= namePropDescriptor &&
	          sampleLines[RunInRootFrame] !== controlLines[namePropDescriptor];

	        )
	          namePropDescriptor--;
	      for (
	        ;
	        1 <= RunInRootFrame && 0 <= namePropDescriptor;
	        RunInRootFrame--, namePropDescriptor--
	      )
	        if (sampleLines[RunInRootFrame] !== controlLines[namePropDescriptor]) {
	          if (1 !== RunInRootFrame || 1 !== namePropDescriptor) {
	            do
	              if (
	                (RunInRootFrame--,
	                namePropDescriptor--,
	                0 > namePropDescriptor ||
	                  sampleLines[RunInRootFrame] !==
	                    controlLines[namePropDescriptor])
	              ) {
	                var frame =
	                  "\n" +
	                  sampleLines[RunInRootFrame].replace(" at new ", " at ");
	                fn.displayName &&
	                  frame.includes("<anonymous>") &&
	                  (frame = frame.replace("<anonymous>", fn.displayName));
	                return frame;
	              }
	            while (1 <= RunInRootFrame && 0 <= namePropDescriptor);
	          }
	          break;
	        }
	    }
	  } finally {
	    (reentry = false), (Error.prepareStackTrace = previousPrepareStackTrace);
	  }
	  return (previousPrepareStackTrace = fn ? fn.displayName || fn.name : "")
	    ? describeBuiltInComponentFrame(previousPrepareStackTrace)
	    : "";
	}
	function describeFiber(fiber, childFiber) {
	  switch (fiber.tag) {
	    case 26:
	    case 27:
	    case 5:
	      return describeBuiltInComponentFrame(fiber.type);
	    case 16:
	      return describeBuiltInComponentFrame("Lazy");
	    case 13:
	      return fiber.child !== childFiber && null !== childFiber
	        ? describeBuiltInComponentFrame("Suspense Fallback")
	        : describeBuiltInComponentFrame("Suspense");
	    case 19:
	      return describeBuiltInComponentFrame("SuspenseList");
	    case 0:
	    case 15:
	      return describeNativeComponentFrame(fiber.type, false);
	    case 11:
	      return describeNativeComponentFrame(fiber.type.render, false);
	    case 1:
	      return describeNativeComponentFrame(fiber.type, true);
	    case 31:
	      return describeBuiltInComponentFrame("Activity");
	    case 30:
	      return describeBuiltInComponentFrame("ViewTransition");
	    default:
	      return "";
	  }
	}
	function getStackByFiberInDevAndProd(workInProgress) {
	  try {
	    var info = "",
	      previous = null;
	    do
	      (info += describeFiber(workInProgress, previous)),
	        (previous = workInProgress),
	        (workInProgress = workInProgress.return);
	    while (workInProgress);
	    return info;
	  } catch (x) {
	    return "\nError generating stack: " + x.message + "\n" + x.stack;
	  }
	}
	var hasOwnProperty = Object.prototype.hasOwnProperty,
	  scheduleCallback$3 = Scheduler.unstable_scheduleCallback,
	  cancelCallback$1 = Scheduler.unstable_cancelCallback,
	  shouldYield = Scheduler.unstable_shouldYield,
	  requestPaint = Scheduler.unstable_requestPaint,
	  now = Scheduler.unstable_now,
	  getCurrentPriorityLevel = Scheduler.unstable_getCurrentPriorityLevel,
	  ImmediatePriority = Scheduler.unstable_ImmediatePriority,
	  UserBlockingPriority = Scheduler.unstable_UserBlockingPriority,
	  NormalPriority$1 = Scheduler.unstable_NormalPriority,
	  LowPriority = Scheduler.unstable_LowPriority,
	  IdlePriority = Scheduler.unstable_IdlePriority,
	  log$1 = Scheduler.log,
	  unstable_setDisableYieldValue = Scheduler.unstable_setDisableYieldValue,
	  rendererID = null,
	  injectedHook = null;
	function setIsStrictModeForDevtools(newIsStrictMode) {
	  "function" === typeof log$1 && unstable_setDisableYieldValue(newIsStrictMode);
	  if (injectedHook && "function" === typeof injectedHook.setStrictMode)
	    try {
	      injectedHook.setStrictMode(rendererID, newIsStrictMode);
	    } catch (err) {}
	}
	var clz32 = Math.clz32 ? Math.clz32 : clz32Fallback,
	  log = Math.log,
	  LN2 = Math.LN2;
	function clz32Fallback(x) {
	  x >>>= 0;
	  return 0 === x ? 32 : (31 - ((log(x) / LN2) | 0)) | 0;
	}
	var nextTransitionUpdateLane = 256,
	  nextTransitionDeferredLane = 262144,
	  nextRetryLane = 4194304;
	function getHighestPriorityLanes(lanes) {
	  var pendingSyncLanes = lanes & 42;
	  if (0 !== pendingSyncLanes) return pendingSyncLanes;
	  switch (lanes & -lanes) {
	    case 1:
	      return 1;
	    case 2:
	      return 2;
	    case 4:
	      return 4;
	    case 8:
	      return 8;
	    case 16:
	      return 16;
	    case 32:
	      return 32;
	    case 64:
	      return 64;
	    case 128:
	      return 128;
	    case 256:
	    case 512:
	    case 1024:
	    case 2048:
	    case 4096:
	    case 8192:
	    case 16384:
	    case 32768:
	    case 65536:
	    case 131072:
	      return lanes & -lanes;
	    case 262144:
	    case 524288:
	    case 1048576:
	    case 2097152:
	      return lanes & 3932160;
	    case 4194304:
	    case 8388608:
	    case 16777216:
	    case 33554432:
	      return lanes & 62914560;
	    case 67108864:
	      return 67108864;
	    case 134217728:
	      return 134217728;
	    case 268435456:
	      return 268435456;
	    case 536870912:
	      return 536870912;
	    case 1073741824:
	      return 0;
	    default:
	      return lanes;
	  }
	}
	function getNextLanes(root, wipLanes, rootHasPendingCommit) {
	  var pendingLanes = root.pendingLanes;
	  if (0 === pendingLanes) return 0;
	  var nextLanes = 0,
	    suspendedLanes = root.suspendedLanes,
	    pingedLanes = root.pingedLanes;
	  root = root.warmLanes;
	  var nonIdlePendingLanes = pendingLanes & 134217727;
	  0 !== nonIdlePendingLanes
	    ? ((pendingLanes = nonIdlePendingLanes & ~suspendedLanes),
	      0 !== pendingLanes
	        ? (nextLanes = getHighestPriorityLanes(pendingLanes))
	        : ((pingedLanes &= nonIdlePendingLanes),
	          0 !== pingedLanes
	            ? (nextLanes = getHighestPriorityLanes(pingedLanes))
	            : rootHasPendingCommit ||
	              ((rootHasPendingCommit = nonIdlePendingLanes & ~root),
	              0 !== rootHasPendingCommit &&
	                (nextLanes = getHighestPriorityLanes(rootHasPendingCommit)))))
	    : ((nonIdlePendingLanes = pendingLanes & ~suspendedLanes),
	      0 !== nonIdlePendingLanes
	        ? (nextLanes = getHighestPriorityLanes(nonIdlePendingLanes))
	        : 0 !== pingedLanes
	          ? (nextLanes = getHighestPriorityLanes(pingedLanes))
	          : rootHasPendingCommit ||
	            ((rootHasPendingCommit = pendingLanes & ~root),
	            0 !== rootHasPendingCommit &&
	              (nextLanes = getHighestPriorityLanes(rootHasPendingCommit))));
	  return 0 === nextLanes
	    ? 0
	    : 0 !== wipLanes &&
	        wipLanes !== nextLanes &&
	        0 === (wipLanes & suspendedLanes) &&
	        ((suspendedLanes = nextLanes & -nextLanes),
	        (rootHasPendingCommit = wipLanes & -wipLanes),
	        suspendedLanes >= rootHasPendingCommit ||
	          (32 === suspendedLanes && 0 !== (rootHasPendingCommit & 4194048)))
	      ? wipLanes
	      : nextLanes;
	}
	function checkIfRootIsPrerendering(root, renderLanes) {
	  return (
	    0 ===
	    (root.pendingLanes &
	      ~(root.suspendedLanes & ~root.pingedLanes) &
	      renderLanes)
	  );
	}
	function getEntangledLanes(root, renderLanes) {
	  0 !== (renderLanes & 8) && (renderLanes |= renderLanes & 32);
	  var allEntangledLanes = root.entangledLanes;
	  if (0 !== allEntangledLanes)
	    for (
	      root = root.entanglements, allEntangledLanes &= renderLanes;
	      0 < allEntangledLanes;

	    ) {
	      var index$4 = 31 - clz32(allEntangledLanes),
	        lane = 1 << index$4;
	      renderLanes |= root[index$4];
	      allEntangledLanes &= ~lane;
	    }
	  return renderLanes;
	}
	function computeExpirationTime(lane, currentTime) {
	  switch (lane) {
	    case 1:
	    case 2:
	    case 4:
	    case 8:
	    case 64:
	      return currentTime + 250;
	    case 16:
	    case 32:
	    case 128:
	    case 256:
	    case 512:
	    case 1024:
	    case 2048:
	    case 4096:
	    case 8192:
	    case 16384:
	    case 32768:
	    case 65536:
	    case 131072:
	    case 262144:
	    case 524288:
	    case 1048576:
	    case 2097152:
	      return currentTime + 5e3;
	    case 4194304:
	    case 8388608:
	    case 16777216:
	    case 33554432:
	      return -1;
	    case 67108864:
	    case 134217728:
	    case 268435456:
	    case 536870912:
	    case 1073741824:
	      return -1;
	    default:
	      return -1;
	  }
	}
	function claimNextRetryLane() {
	  var lane = nextRetryLane;
	  nextRetryLane <<= 1;
	  0 === (nextRetryLane & 62914560) && (nextRetryLane = 4194304);
	  return lane;
	}
	function createLaneMap(initial) {
	  for (var laneMap = [], i = 0; 31 > i; i++) laneMap.push(initial);
	  return laneMap;
	}
	function markRootUpdated$1(root, updateLane) {
	  root.pendingLanes |= updateLane;
	  268435456 !== updateLane &&
	    ((root.suspendedLanes = 0), (root.pingedLanes = 0), (root.warmLanes = 0));
	}
	function markRootFinished(
	  root,
	  finishedLanes,
	  remainingLanes,
	  spawnedLane,
	  updatedLanes,
	  suspendedRetryLanes
	) {
	  var previouslyPendingLanes = root.pendingLanes;
	  root.pendingLanes = remainingLanes;
	  root.suspendedLanes = 0;
	  root.pingedLanes = 0;
	  root.warmLanes = 0;
	  root.expiredLanes &= remainingLanes;
	  root.entangledLanes &= remainingLanes;
	  root.errorRecoveryDisabledLanes &= remainingLanes;
	  root.shellSuspendCounter = 0;
	  var entanglements = root.entanglements,
	    expirationTimes = root.expirationTimes,
	    hiddenUpdates = root.hiddenUpdates;
	  for (
	    remainingLanes = previouslyPendingLanes & ~remainingLanes;
	    0 < remainingLanes;

	  ) {
	    var index$7 = 31 - clz32(remainingLanes),
	      lane = 1 << index$7;
	    entanglements[index$7] = 0;
	    expirationTimes[index$7] = -1;
	    var hiddenUpdatesForLane = hiddenUpdates[index$7];
	    if (null !== hiddenUpdatesForLane)
	      for (
	        hiddenUpdates[index$7] = null, index$7 = 0;
	        index$7 < hiddenUpdatesForLane.length;
	        index$7++
	      ) {
	        var update = hiddenUpdatesForLane[index$7];
	        null !== update && (update.lane &= -536870913);
	      }
	    remainingLanes &= ~lane;
	  }
	  0 !== spawnedLane && markSpawnedDeferredLane(root, spawnedLane, 0);
	  0 !== suspendedRetryLanes &&
	    0 === updatedLanes &&
	    0 !== root.tag &&
	    (root.suspendedLanes |=
	      suspendedRetryLanes & ~(previouslyPendingLanes & ~finishedLanes));
	}
	function markSpawnedDeferredLane(root, spawnedLane, entangledLanes) {
	  root.pendingLanes |= spawnedLane;
	  root.suspendedLanes &= ~spawnedLane;
	  var spawnedLaneIndex = 31 - clz32(spawnedLane);
	  root.entangledLanes |= spawnedLane;
	  root.entanglements[spawnedLaneIndex] =
	    root.entanglements[spawnedLaneIndex] |
	    1073741824 |
	    (entangledLanes & 261930);
	}
	function markRootEntangled(root, entangledLanes) {
	  var rootEntangledLanes = (root.entangledLanes |= entangledLanes);
	  for (root = root.entanglements; rootEntangledLanes; ) {
	    var index$8 = 31 - clz32(rootEntangledLanes),
	      lane = 1 << index$8;
	    (lane & entangledLanes) | (root[index$8] & entangledLanes) &&
	      (root[index$8] |= entangledLanes);
	    rootEntangledLanes &= ~lane;
	  }
	}
	function getBumpedLaneForHydration(root, renderLanes) {
	  var renderLane = renderLanes & -renderLanes;
	  renderLane =
	    0 !== (renderLane & 42) ? 1 : getBumpedLaneForHydrationByLane(renderLane);
	  return 0 !== (renderLane & (root.suspendedLanes | renderLanes))
	    ? 0
	    : renderLane;
	}
	function getBumpedLaneForHydrationByLane(lane) {
	  switch (lane) {
	    case 2:
	      lane = 1;
	      break;
	    case 8:
	      lane = 4;
	      break;
	    case 32:
	      lane = 16;
	      break;
	    case 256:
	    case 512:
	    case 1024:
	    case 2048:
	    case 4096:
	    case 8192:
	    case 16384:
	    case 32768:
	    case 65536:
	    case 131072:
	    case 262144:
	    case 524288:
	    case 1048576:
	    case 2097152:
	    case 4194304:
	    case 8388608:
	    case 16777216:
	    case 33554432:
	      lane = 128;
	      break;
	    case 268435456:
	      lane = 134217728;
	      break;
	    default:
	      lane = 0;
	  }
	  return lane;
	}
	function lanesToEventPriority(lanes) {
	  lanes &= -lanes;
	  return 2 < lanes
	    ? 8 < lanes
	      ? 0 !== (lanes & 134217727)
	        ? 32
	        : 268435456
	      : 8
	    : 2;
	}
	function resolveUpdatePriority() {
	  var updatePriority = ReactDOMSharedInternals.p;
	  if (0 !== updatePriority) return updatePriority;
	  updatePriority = window.event;
	  return void 0 === updatePriority ? 32 : getEventPriority(updatePriority.type);
	}
	function runWithPriority(priority, fn) {
	  var previousPriority = ReactDOMSharedInternals.p;
	  try {
	    return (ReactDOMSharedInternals.p = priority), fn();
	  } finally {
	    ReactDOMSharedInternals.p = previousPriority;
	  }
	}
	var randomKey = Math.random().toString(36).slice(2),
	  internalInstanceKey = "__reactFiber$" + randomKey,
	  internalPropsKey = "__reactProps$" + randomKey,
	  internalContainerInstanceKey = "__reactContainer$" + randomKey,
	  internalEventHandlersKey = "__reactEvents$" + randomKey,
	  internalEventHandlerListenersKey = "__reactListeners$" + randomKey,
	  internalEventHandlesSetKey = "__reactHandles$" + randomKey,
	  internalRootNodeResourcesKey = "__reactResources$" + randomKey,
	  internalHoistableMarker = "__reactMarker$" + randomKey,
	  internalLoadPendingKey = "__reactLoad$" + randomKey;
	function detachDeletedInstance(node) {
	  delete node[internalInstanceKey];
	  delete node[internalPropsKey];
	  delete node[internalEventHandlerListenersKey];
	  delete node[internalEventHandlesSetKey];
	}
	function getClosestInstanceFromNode(targetNode) {
	  var targetInst;
	  if ((targetInst = targetNode[internalInstanceKey])) return targetInst;
	  for (var parentNode = targetNode.parentNode; parentNode; ) {
	    if (
	      (targetInst =
	        parentNode[internalContainerInstanceKey] ||
	        parentNode[internalInstanceKey])
	    ) {
	      parentNode = targetInst.alternate;
	      if (
	        null !== targetInst.child ||
	        (null !== parentNode && null !== parentNode.child)
	      )
	        for (
	          targetNode = getParentHydrationBoundary(targetNode);
	          null !== targetNode;

	        ) {
	          if ((parentNode = targetNode[internalInstanceKey])) return parentNode;
	          targetNode = getParentHydrationBoundary(targetNode);
	        }
	      return targetInst;
	    }
	    targetNode = parentNode;
	    parentNode = targetNode.parentNode;
	  }
	  return null;
	}
	function getInstanceFromNode(node) {
	  if (
	    (node = node[internalInstanceKey] || node[internalContainerInstanceKey])
	  ) {
	    var tag = node.tag;
	    if (
	      5 === tag ||
	      6 === tag ||
	      13 === tag ||
	      31 === tag ||
	      26 === tag ||
	      27 === tag ||
	      3 === tag
	    )
	      return node;
	  }
	  return null;
	}
	function getNodeFromInstance(inst) {
	  var tag = inst.tag;
	  if (5 === tag || 26 === tag || 27 === tag || 6 === tag) return inst.stateNode;
	  throw Error(formatProdErrorMessage(33));
	}
	function getResourcesFromRoot(root) {
	  var resources = root[internalRootNodeResourcesKey];
	  resources ||
	    (resources = root[internalRootNodeResourcesKey] =
	      { hoistableStyles: new Map(), hoistableScripts: new Map() });
	  return resources;
	}
	function markNodeAsHoistable(node) {
	  node[internalHoistableMarker] = true;
	}
	function clearPendingLoadOnNode(node) {
	  node[internalLoadPendingKey] = void 0;
	}
	var allNativeEvents = new Set(),
	  registrationNameDependencies = {};
	function registerTwoPhaseEvent(registrationName, dependencies) {
	  registerDirectEvent(registrationName, dependencies);
	  registerDirectEvent(registrationName + "Capture", dependencies);
	}
	function registerDirectEvent(registrationName, dependencies) {
	  registrationNameDependencies[registrationName] = dependencies;
	  for (
	    registrationName = 0;
	    registrationName < dependencies.length;
	    registrationName++
	  )
	    allNativeEvents.add(dependencies[registrationName]);
	}
	var VALID_ATTRIBUTE_NAME_REGEX = RegExp(
	    "^[:A-Z_a-z\\u00C0-\\u00D6\\u00D8-\\u00F6\\u00F8-\\u02FF\\u0370-\\u037D\\u037F-\\u1FFF\\u200C-\\u200D\\u2070-\\u218F\\u2C00-\\u2FEF\\u3001-\\uD7FF\\uF900-\\uFDCF\\uFDF0-\\uFFFD][:A-Z_a-z\\u00C0-\\u00D6\\u00D8-\\u00F6\\u00F8-\\u02FF\\u0370-\\u037D\\u037F-\\u1FFF\\u200C-\\u200D\\u2070-\\u218F\\u2C00-\\u2FEF\\u3001-\\uD7FF\\uF900-\\uFDCF\\uFDF0-\\uFFFD\\-.0-9\\u00B7\\u0300-\\u036F\\u203F-\\u2040]*$"
	  ),
	  illegalAttributeNameCache = {},
	  validatedAttributeNameCache = {};
	function isAttributeNameSafe(attributeName) {
	  if (hasOwnProperty.call(validatedAttributeNameCache, attributeName))
	    return true;
	  if (hasOwnProperty.call(illegalAttributeNameCache, attributeName)) return false;
	  if (VALID_ATTRIBUTE_NAME_REGEX.test(attributeName))
	    return (validatedAttributeNameCache[attributeName] = true);
	  illegalAttributeNameCache[attributeName] = true;
	  return false;
	}
	var viewTransitionMutationContext = false;
	function pushMutationContext() {
	  var prev = viewTransitionMutationContext;
	  viewTransitionMutationContext = false;
	  return prev;
	}
	function setValueForAttribute(node, name, value) {
	  if (isAttributeNameSafe(name))
	    if (null === value) node.removeAttribute(name);
	    else {
	      switch (typeof value) {
	        case "undefined":
	        case "function":
	        case "symbol":
	          node.removeAttribute(name);
	          return;
	        case "boolean":
	          var prefix$10 = name.toLowerCase().slice(0, 5);
	          if ("data-" !== prefix$10 && "aria-" !== prefix$10) {
	            node.removeAttribute(name);
	            return;
	          }
	      }
	      node.setAttribute(name, value);
	    }
	}
	function setValueForKnownAttribute(node, name, value) {
	  if (null === value) node.removeAttribute(name);
	  else {
	    switch (typeof value) {
	      case "undefined":
	      case "function":
	      case "symbol":
	      case "boolean":
	        node.removeAttribute(name);
	        return;
	    }
	    node.setAttribute(name, value);
	  }
	}
	function setValueForNamespacedAttribute(node, namespace, name, value) {
	  if (null === value) node.removeAttribute(name);
	  else {
	    switch (typeof value) {
	      case "undefined":
	      case "function":
	      case "symbol":
	      case "boolean":
	        node.removeAttribute(name);
	        return;
	    }
	    node.setAttributeNS(namespace, name, value);
	  }
	}
	function getToStringValue(value) {
	  switch (typeof value) {
	    case "bigint":
	    case "boolean":
	    case "number":
	    case "string":
	    case "undefined":
	      return value;
	    case "object":
	      return value;
	    default:
	      return "";
	  }
	}
	function isCheckable(elem) {
	  var type = elem.type;
	  return (
	    (elem = elem.nodeName) &&
	    "input" === elem.toLowerCase() &&
	    ("checkbox" === type || "radio" === type)
	  );
	}
	function trackValueOnNode(node, valueField, currentValue) {
	  var descriptor = Object.getOwnPropertyDescriptor(
	    node.constructor.prototype,
	    valueField
	  );
	  if (
	    !node.hasOwnProperty(valueField) &&
	    "undefined" !== typeof descriptor &&
	    "function" === typeof descriptor.get &&
	    "function" === typeof descriptor.set
	  ) {
	    var get = descriptor.get,
	      set = descriptor.set;
	    Object.defineProperty(node, valueField, {
	      configurable: true,
	      get: function () {
	        return get.call(this);
	      },
	      set: function (value) {
	        currentValue = "" + value;
	        set.call(this, value);
	      }
	    });
	    Object.defineProperty(node, valueField, {
	      enumerable: descriptor.enumerable
	    });
	    return {
	      getValue: function () {
	        return currentValue;
	      },
	      setValue: function (value) {
	        currentValue = "" + value;
	      },
	      stopTracking: function () {
	        node._valueTracker = null;
	        delete node[valueField];
	      }
	    };
	  }
	}
	function track(node) {
	  if (!node._valueTracker) {
	    var valueField = isCheckable(node) ? "checked" : "value";
	    node._valueTracker = trackValueOnNode(
	      node,
	      valueField,
	      "" + node[valueField]
	    );
	  }
	}
	function updateValueIfChanged(node) {
	  if (!node) return false;
	  var tracker = node._valueTracker;
	  if (!tracker) return true;
	  var lastValue = tracker.getValue();
	  var value = "";
	  node &&
	    (value = isCheckable(node)
	      ? node.checked
	        ? "true"
	        : "false"
	      : node.value);
	  node = value;
	  return node !== lastValue ? (tracker.setValue(node), true) : false;
	}
	var escapeSelectorAttributeValueInsideDoubleQuotesRegex = /[\n"\\]/g;
	function escapeSelectorAttributeValueInsideDoubleQuotes(value) {
	  return value.replace(
	    escapeSelectorAttributeValueInsideDoubleQuotesRegex,
	    function (ch) {
	      return "\\" + ch.charCodeAt(0).toString(16) + " ";
	    }
	  );
	}
	function updateInput(
	  element,
	  value,
	  defaultValue,
	  lastDefaultValue,
	  checked,
	  defaultChecked,
	  type,
	  name
	) {
	  element.name = "";
	  null != type &&
	  "function" !== typeof type &&
	  "symbol" !== typeof type &&
	  "boolean" !== typeof type
	    ? (element.type = type)
	    : element.removeAttribute("type");
	  if (null != value)
	    if ("number" === type) {
	      if ((0 === value && "" === element.value) || element.value != value)
	        element.value = "" + getToStringValue(value);
	    } else
	      element.value !== "" + getToStringValue(value) &&
	        (element.value = "" + getToStringValue(value));
	  else
	    ("submit" !== type && "reset" !== type) || element.removeAttribute("value");
	  null != value
	    ? "number" === type && element.value == value
	      ? setDefaultValue(element, getToStringValue(element.value))
	      : setDefaultValue(element, getToStringValue(value))
	    : null != defaultValue
	      ? setDefaultValue(element, getToStringValue(defaultValue))
	      : null != lastDefaultValue && element.removeAttribute("value");
	  null == checked &&
	    null != defaultChecked &&
	    (element.defaultChecked = !!defaultChecked);
	  null != checked &&
	    (element.checked =
	      checked && "function" !== typeof checked && "symbol" !== typeof checked);
	  null != name &&
	  "function" !== typeof name &&
	  "symbol" !== typeof name &&
	  "boolean" !== typeof name
	    ? (element.name = "" + getToStringValue(name))
	    : element.removeAttribute("name");
	}
	function initInput(
	  element,
	  value,
	  defaultValue,
	  checked,
	  defaultChecked,
	  type,
	  name,
	  isHydrating
	) {
	  null != type &&
	    "function" !== typeof type &&
	    "symbol" !== typeof type &&
	    "boolean" !== typeof type &&
	    (element.type = type);
	  if (null != value || null != defaultValue) {
	    if (
	      !(
	        ("submit" !== type && "reset" !== type) ||
	        (void 0 !== value && null !== value)
	      )
	    ) {
	      track(element);
	      return;
	    }
	    defaultValue =
	      null != defaultValue ? "" + getToStringValue(defaultValue) : "";
	    value = null != value ? "" + getToStringValue(value) : defaultValue;
	    isHydrating || value === element.value || (element.value = value);
	    element.defaultValue = value;
	  }
	  checked = null != checked ? checked : defaultChecked;
	  checked =
	    "function" !== typeof checked && "symbol" !== typeof checked && !!checked;
	  element.checked = isHydrating ? element.checked : !!checked;
	  element.defaultChecked = !!checked;
	  null != name &&
	    "function" !== typeof name &&
	    "symbol" !== typeof name &&
	    "boolean" !== typeof name &&
	    (element.name = name);
	  track(element);
	}
	function setDefaultValue(node, value) {
	  node.defaultValue !== "" + value && (node.defaultValue = "" + value);
	}
	function updateOptions(node, multiple, propValue, setDefaultSelected) {
	  node = node.options;
	  if (multiple) {
	    multiple = {};
	    for (var i = 0; i < propValue.length; i++)
	      multiple["$" + propValue[i]] = true;
	    for (propValue = 0; propValue < node.length; propValue++)
	      (i = multiple.hasOwnProperty("$" + node[propValue].value)),
	        node[propValue].selected !== i && (node[propValue].selected = i),
	        i && setDefaultSelected && (node[propValue].defaultSelected = true);
	  } else {
	    propValue = "" + getToStringValue(propValue);
	    multiple = null;
	    for (i = 0; i < node.length; i++) {
	      if (node[i].value === propValue) {
	        node[i].selected = true;
	        setDefaultSelected && (node[i].defaultSelected = true);
	        return;
	      }
	      null !== multiple || node[i].disabled || (multiple = node[i]);
	    }
	    null !== multiple && (multiple.selected = true);
	  }
	}
	function updateTextarea(element, value, defaultValue) {
	  if (
	    null != value &&
	    ((value = "" + getToStringValue(value)),
	    value !== element.value && (element.value = value),
	    null == defaultValue)
	  ) {
	    element.defaultValue !== value && (element.defaultValue = value);
	    return;
	  }
	  element.defaultValue =
	    null != defaultValue ? "" + getToStringValue(defaultValue) : "";
	}
	function initTextarea(element, value, defaultValue, children) {
	  if (null == value) {
	    if (null != children) {
	      if (null != defaultValue) throw Error(formatProdErrorMessage(92));
	      if (isArrayImpl(children)) {
	        if (1 < children.length) throw Error(formatProdErrorMessage(93));
	        children = children[0];
	      }
	      defaultValue = children;
	    }
	    null == defaultValue && (defaultValue = "");
	    value = defaultValue;
	  }
	  defaultValue = getToStringValue(value);
	  element.defaultValue = defaultValue;
	  children = element.textContent;
	  children === defaultValue &&
	    "" !== children &&
	    null !== children &&
	    (element.value = children);
	  track(element);
	}
	function setTextContent(node, text) {
	  if (text) {
	    var firstChild = node.firstChild;
	    if (
	      firstChild &&
	      firstChild === node.lastChild &&
	      3 === firstChild.nodeType
	    ) {
	      firstChild.nodeValue = text;
	      return;
	    }
	  }
	  node.textContent = text;
	}
	var unitlessNumbers = new Set(
	  "animationIterationCount aspectRatio borderImageOutset borderImageSlice borderImageWidth boxFlex boxFlexGroup boxOrdinalGroup columnCount columns flex flexGrow flexPositive flexShrink flexNegative flexOrder gridArea gridRow gridRowEnd gridRowSpan gridRowStart gridColumn gridColumnEnd gridColumnSpan gridColumnStart fontWeight lineClamp lineHeight opacity order orphans scale tabSize widows zIndex zoom fillOpacity floodOpacity stopOpacity strokeDasharray strokeDashoffset strokeMiterlimit strokeOpacity strokeWidth MozAnimationIterationCount MozBoxFlex MozBoxFlexGroup MozLineClamp msAnimationIterationCount msFlex msZoom msFlexGrow msFlexNegative msFlexOrder msFlexPositive msFlexShrink msGridColumn msGridColumnSpan msGridRow msGridRowSpan WebkitAnimationIterationCount WebkitBoxFlex WebKitBoxFlexGroup WebkitBoxOrdinalGroup WebkitColumnCount WebkitColumns WebkitFlex WebkitFlexGrow WebkitFlexPositive WebkitFlexShrink WebkitLineClamp".split(
	    " "
	  )
	);
	function setValueForStyle(style, styleName, value) {
	  var isCustomProperty = 0 === styleName.indexOf("--");
	  null == value || "boolean" === typeof value || "" === value
	    ? isCustomProperty
	      ? style.setProperty(styleName, "")
	      : "float" === styleName
	        ? (style.cssFloat = "")
	        : (style[styleName] = "")
	    : isCustomProperty
	      ? style.setProperty(styleName, value)
	      : "number" !== typeof value ||
	          0 === value ||
	          unitlessNumbers.has(styleName)
	        ? "float" === styleName
	          ? (style.cssFloat = value)
	          : (style[styleName] = ("" + value).trim())
	        : (style[styleName] = value + "px");
	}
	function setValueForStyles(node, styles, prevStyles) {
	  if (null != styles && "object" !== typeof styles)
	    throw Error(formatProdErrorMessage(62));
	  node = node.style;
	  if (null != prevStyles) {
	    for (var styleName in prevStyles)
	      !prevStyles.hasOwnProperty(styleName) ||
	        (null != styles && styles.hasOwnProperty(styleName)) ||
	        (0 === styleName.indexOf("--")
	          ? node.setProperty(styleName, "")
	          : "float" === styleName
	            ? (node.cssFloat = "")
	            : (node[styleName] = ""),
	        (viewTransitionMutationContext = true));
	    for (var styleName$16 in styles)
	      (styleName = styles[styleName$16]),
	        styles.hasOwnProperty(styleName$16) &&
	          prevStyles[styleName$16] !== styleName &&
	          (setValueForStyle(node, styleName$16, styleName),
	          (viewTransitionMutationContext = true));
	  } else
	    for (var styleName$17 in styles)
	      styles.hasOwnProperty(styleName$17) &&
	        setValueForStyle(node, styleName$17, styles[styleName$17]);
	}
	function isCustomElement(tagName) {
	  if (-1 === tagName.indexOf("-")) return false;
	  switch (tagName) {
	    case "annotation-xml":
	    case "color-profile":
	    case "font-face":
	    case "font-face-src":
	    case "font-face-uri":
	    case "font-face-format":
	    case "font-face-name":
	    case "missing-glyph":
	      return false;
	    default:
	      return true;
	  }
	}
	var aliases = new Map([
	    ["acceptCharset", "accept-charset"],
	    ["htmlFor", "for"],
	    ["httpEquiv", "http-equiv"],
	    ["crossOrigin", "crossorigin"],
	    ["accentHeight", "accent-height"],
	    ["alignmentBaseline", "alignment-baseline"],
	    ["arabicForm", "arabic-form"],
	    ["baselineShift", "baseline-shift"],
	    ["capHeight", "cap-height"],
	    ["clipPath", "clip-path"],
	    ["clipRule", "clip-rule"],
	    ["colorInterpolation", "color-interpolation"],
	    ["colorInterpolationFilters", "color-interpolation-filters"],
	    ["colorProfile", "color-profile"],
	    ["colorRendering", "color-rendering"],
	    ["dominantBaseline", "dominant-baseline"],
	    ["enableBackground", "enable-background"],
	    ["fillOpacity", "fill-opacity"],
	    ["fillRule", "fill-rule"],
	    ["floodColor", "flood-color"],
	    ["floodOpacity", "flood-opacity"],
	    ["fontFamily", "font-family"],
	    ["fontSize", "font-size"],
	    ["fontSizeAdjust", "font-size-adjust"],
	    ["fontStretch", "font-stretch"],
	    ["fontStyle", "font-style"],
	    ["fontVariant", "font-variant"],
	    ["fontWeight", "font-weight"],
	    ["glyphName", "glyph-name"],
	    ["glyphOrientationHorizontal", "glyph-orientation-horizontal"],
	    ["glyphOrientationVertical", "glyph-orientation-vertical"],
	    ["horizAdvX", "horiz-adv-x"],
	    ["horizOriginX", "horiz-origin-x"],
	    ["imageRendering", "image-rendering"],
	    ["letterSpacing", "letter-spacing"],
	    ["lightingColor", "lighting-color"],
	    ["markerEnd", "marker-end"],
	    ["markerMid", "marker-mid"],
	    ["markerStart", "marker-start"],
	    ["maskType", "mask-type"],
	    ["overlinePosition", "overline-position"],
	    ["overlineThickness", "overline-thickness"],
	    ["paintOrder", "paint-order"],
	    ["panose-1", "panose-1"],
	    ["pointerEvents", "pointer-events"],
	    ["renderingIntent", "rendering-intent"],
	    ["shapeRendering", "shape-rendering"],
	    ["stopColor", "stop-color"],
	    ["stopOpacity", "stop-opacity"],
	    ["strikethroughPosition", "strikethrough-position"],
	    ["strikethroughThickness", "strikethrough-thickness"],
	    ["strokeDasharray", "stroke-dasharray"],
	    ["strokeDashoffset", "stroke-dashoffset"],
	    ["strokeLinecap", "stroke-linecap"],
	    ["strokeLinejoin", "stroke-linejoin"],
	    ["strokeMiterlimit", "stroke-miterlimit"],
	    ["strokeOpacity", "stroke-opacity"],
	    ["strokeWidth", "stroke-width"],
	    ["textAnchor", "text-anchor"],
	    ["textDecoration", "text-decoration"],
	    ["textRendering", "text-rendering"],
	    ["transformOrigin", "transform-origin"],
	    ["underlinePosition", "underline-position"],
	    ["underlineThickness", "underline-thickness"],
	    ["unicodeBidi", "unicode-bidi"],
	    ["unicodeRange", "unicode-range"],
	    ["unitsPerEm", "units-per-em"],
	    ["vAlphabetic", "v-alphabetic"],
	    ["vHanging", "v-hanging"],
	    ["vIdeographic", "v-ideographic"],
	    ["vMathematical", "v-mathematical"],
	    ["vectorEffect", "vector-effect"],
	    ["vertAdvY", "vert-adv-y"],
	    ["vertOriginX", "vert-origin-x"],
	    ["vertOriginY", "vert-origin-y"],
	    ["wordSpacing", "word-spacing"],
	    ["writingMode", "writing-mode"],
	    ["xmlnsXlink", "xmlns:xlink"],
	    ["xHeight", "x-height"]
	  ]),
	  isJavaScriptProtocol =
	    /^[\u0000-\u001F ]*j[\r\n\t]*a[\r\n\t]*v[\r\n\t]*a[\r\n\t]*s[\r\n\t]*c[\r\n\t]*r[\r\n\t]*i[\r\n\t]*p[\r\n\t]*t[\r\n\t]*:/i;
	function sanitizeURL(url) {
	  return isJavaScriptProtocol.test("" + url)
	    ? "javascript:throw new Error('React has blocked a javascript: URL as a security precaution.')"
	    : url;
	}
	function noop$1() {}
	var currentReplayingEvent = null;
	function getEventTarget(nativeEvent) {
	  nativeEvent = nativeEvent.target || nativeEvent.srcElement || window;
	  nativeEvent.correspondingUseElement &&
	    (nativeEvent = nativeEvent.correspondingUseElement);
	  return 3 === nativeEvent.nodeType ? nativeEvent.parentNode : nativeEvent;
	}
	var restoreTarget = null,
	  restoreQueue = null;
	function restoreStateOfTarget(target) {
	  var internalInstance = getInstanceFromNode(target);
	  if (internalInstance && (target = internalInstance.stateNode)) {
	    var props = target[internalPropsKey] || null;
	    a: switch (((target = internalInstance.stateNode), internalInstance.type)) {
	      case "input":
	        updateInput(
	          target,
	          props.value,
	          props.defaultValue,
	          props.defaultValue,
	          props.checked,
	          props.defaultChecked,
	          props.type,
	          props.name
	        );
	        internalInstance = props.name;
	        if ("radio" === props.type && null != internalInstance) {
	          for (props = target; props.parentNode; ) props = props.parentNode;
	          props = props.querySelectorAll(
	            'input[name="' +
	              escapeSelectorAttributeValueInsideDoubleQuotes(
	                "" + internalInstance
	              ) +
	              '"][type="radio"]'
	          );
	          for (
	            internalInstance = 0;
	            internalInstance < props.length;
	            internalInstance++
	          ) {
	            var otherNode = props[internalInstance];
	            if (otherNode !== target && otherNode.form === target.form) {
	              var otherProps = otherNode[internalPropsKey] || null;
	              if (!otherProps) throw Error(formatProdErrorMessage(90));
	              updateInput(
	                otherNode,
	                otherProps.value,
	                otherProps.defaultValue,
	                otherProps.defaultValue,
	                otherProps.checked,
	                otherProps.defaultChecked,
	                otherProps.type,
	                otherProps.name
	              );
	            }
	          }
	          for (
	            internalInstance = 0;
	            internalInstance < props.length;
	            internalInstance++
	          )
	            (otherNode = props[internalInstance]),
	              otherNode.form === target.form && updateValueIfChanged(otherNode);
	        }
	        break a;
	      case "textarea":
	        updateTextarea(target, props.value, props.defaultValue);
	        break a;
	      case "select":
	        (internalInstance = props.value),
	          null != internalInstance &&
	            updateOptions(target, !!props.multiple, internalInstance, false);
	    }
	  }
	}
	var isInsideEventHandler = false;
	function batchedUpdates$1(fn, a, b) {
	  if (isInsideEventHandler) return fn(a, b);
	  isInsideEventHandler = true;
	  try {
	    var JSCompiler_inline_result = fn(a);
	    return JSCompiler_inline_result;
	  } finally {
	    if (
	      ((isInsideEventHandler = false),
	      null !== restoreTarget || null !== restoreQueue)
	    )
	      if (
	        (flushSyncWork$1(),
	        restoreTarget &&
	          ((a = restoreTarget),
	          (fn = restoreQueue),
	          (restoreQueue = restoreTarget = null),
	          restoreStateOfTarget(a),
	          fn))
	      )
	        for (a = 0; a < fn.length; a++) restoreStateOfTarget(fn[a]);
	  }
	}
	function getListener(inst, registrationName) {
	  var stateNode = inst.stateNode;
	  if (null === stateNode) return null;
	  var props = stateNode[internalPropsKey] || null;
	  if (null === props) return null;
	  stateNode = props[registrationName];
	  a: switch (registrationName) {
	    case "onClick":
	    case "onClickCapture":
	    case "onDoubleClick":
	    case "onDoubleClickCapture":
	    case "onMouseDown":
	    case "onMouseDownCapture":
	    case "onMouseMove":
	    case "onMouseMoveCapture":
	    case "onMouseUp":
	    case "onMouseUpCapture":
	    case "onMouseEnter":
	      (props = !props.disabled) ||
	        ((inst = inst.type),
	        (props = !(
	          "button" === inst ||
	          "input" === inst ||
	          "select" === inst ||
	          "textarea" === inst
	        )));
	      inst = !props;
	      break a;
	    default:
	      inst = false;
	  }
	  if (inst) return null;
	  if (stateNode && "function" !== typeof stateNode)
	    throw Error(
	      formatProdErrorMessage(231, registrationName, typeof stateNode)
	    );
	  return stateNode;
	}
	var canUseDOM = !(
	    "undefined" === typeof window ||
	    "undefined" === typeof window.document ||
	    "undefined" === typeof window.document.createElement
	  ),
	  passiveBrowserEventsSupported = false;
	if (canUseDOM)
	  try {
	    var options = {};
	    Object.defineProperty(options, "passive", {
	      get: function () {
	        passiveBrowserEventsSupported = !0;
	      }
	    });
	    window.addEventListener("test", options, options);
	    window.removeEventListener("test", options, options);
	  } catch (e) {
	    passiveBrowserEventsSupported = false;
	  }
	var root = null,
	  startText = null,
	  fallbackText = null;
	function getData() {
	  if (fallbackText) return fallbackText;
	  var start,
	    startValue = startText,
	    startLength = startValue.length,
	    end,
	    endValue = "value" in root ? root.value : root.textContent,
	    endLength = endValue.length;
	  for (
	    start = 0;
	    start < startLength && startValue[start] === endValue[start];
	    start++
	  );
	  var minEnd = startLength - start;
	  for (
	    end = 1;
	    end <= minEnd &&
	    startValue[startLength - end] === endValue[endLength - end];
	    end++
	  );
	  return (fallbackText = endValue.slice(start, 1 < end ? 1 - end : void 0));
	}
	function getEventCharCode(nativeEvent) {
	  var keyCode = nativeEvent.keyCode;
	  "charCode" in nativeEvent
	    ? ((nativeEvent = nativeEvent.charCode),
	      0 === nativeEvent && 13 === keyCode && (nativeEvent = 13))
	    : (nativeEvent = keyCode);
	  10 === nativeEvent && (nativeEvent = 13);
	  return 32 <= nativeEvent || 13 === nativeEvent ? nativeEvent : 0;
	}
	function functionThatReturnsTrue() {
	  return true;
	}
	function functionThatReturnsFalse() {
	  return false;
	}
	function createSyntheticEvent(Interface) {
	  function SyntheticBaseEvent(
	    reactName,
	    reactEventType,
	    targetInst,
	    nativeEvent,
	    nativeEventTarget
	  ) {
	    this._reactName = reactName;
	    this._targetInst = targetInst;
	    this.type = reactEventType;
	    this.nativeEvent = nativeEvent;
	    this.target = nativeEventTarget;
	    this.currentTarget = null;
	    for (var propName in Interface)
	      Interface.hasOwnProperty(propName) &&
	        ((reactName = Interface[propName]),
	        (this[propName] = reactName
	          ? reactName(nativeEvent)
	          : nativeEvent[propName]));
	    this.isDefaultPrevented = (
	      null != nativeEvent.defaultPrevented
	        ? nativeEvent.defaultPrevented
	        : false === nativeEvent.returnValue
	    )
	      ? functionThatReturnsTrue
	      : functionThatReturnsFalse;
	    this.isPropagationStopped = functionThatReturnsFalse;
	    return this;
	  }
	  assign(SyntheticBaseEvent.prototype, {
	    preventDefault: function () {
	      this.defaultPrevented = true;
	      var event = this.nativeEvent;
	      event &&
	        (event.preventDefault
	          ? event.preventDefault()
	          : "unknown" !== typeof event.returnValue && (event.returnValue = false),
	        (this.isDefaultPrevented = functionThatReturnsTrue));
	    },
	    stopPropagation: function () {
	      var event = this.nativeEvent;
	      event &&
	        (event.stopPropagation
	          ? event.stopPropagation()
	          : "unknown" !== typeof event.cancelBubble &&
	            (event.cancelBubble = true),
	        (this.isPropagationStopped = functionThatReturnsTrue));
	    },
	    persist: function () {},
	    isPersistent: functionThatReturnsTrue
	  });
	  return SyntheticBaseEvent;
	}
	var EventInterface = {
	    eventPhase: 0,
	    bubbles: 0,
	    cancelable: 0,
	    timeStamp: function (event) {
	      return event.timeStamp || Date.now();
	    },
	    defaultPrevented: 0,
	    isTrusted: 0
	  },
	  SyntheticEvent = createSyntheticEvent(EventInterface),
	  UIEventInterface = assign({}, EventInterface, { view: 0, detail: 0 }),
	  SyntheticUIEvent = createSyntheticEvent(UIEventInterface),
	  lastMovementX,
	  lastMovementY,
	  lastMouseEvent,
	  MouseEventInterface = assign({}, UIEventInterface, {
	    screenX: 0,
	    screenY: 0,
	    clientX: 0,
	    clientY: 0,
	    pageX: 0,
	    pageY: 0,
	    ctrlKey: 0,
	    shiftKey: 0,
	    altKey: 0,
	    metaKey: 0,
	    getModifierState: getEventModifierState,
	    button: 0,
	    buttons: 0,
	    relatedTarget: function (event) {
	      return void 0 === event.relatedTarget
	        ? event.fromElement === event.srcElement
	          ? event.toElement
	          : event.fromElement
	        : event.relatedTarget;
	    },
	    movementX: function (event) {
	      if ("movementX" in event) return event.movementX;
	      event !== lastMouseEvent &&
	        (lastMouseEvent && "mousemove" === event.type
	          ? ((lastMovementX = event.screenX - lastMouseEvent.screenX),
	            (lastMovementY = event.screenY - lastMouseEvent.screenY))
	          : (lastMovementY = lastMovementX = 0),
	        (lastMouseEvent = event));
	      return lastMovementX;
	    },
	    movementY: function (event) {
	      return "movementY" in event ? event.movementY : lastMovementY;
	    }
	  }),
	  SyntheticMouseEvent = createSyntheticEvent(MouseEventInterface),
	  DragEventInterface = assign({}, MouseEventInterface, { dataTransfer: 0 }),
	  SyntheticDragEvent = createSyntheticEvent(DragEventInterface),
	  FocusEventInterface = assign({}, UIEventInterface, { relatedTarget: 0 }),
	  SyntheticFocusEvent = createSyntheticEvent(FocusEventInterface),
	  AnimationEventInterface = assign({}, EventInterface, {
	    animationName: 0,
	    elapsedTime: 0,
	    pseudoElement: 0
	  }),
	  SyntheticAnimationEvent = createSyntheticEvent(AnimationEventInterface),
	  ClipboardEventInterface = assign({}, EventInterface, {
	    clipboardData: function (event) {
	      return "clipboardData" in event
	        ? event.clipboardData
	        : window.clipboardData;
	    }
	  }),
	  SyntheticClipboardEvent = createSyntheticEvent(ClipboardEventInterface),
	  CompositionEventInterface = assign({}, EventInterface, { data: 0 }),
	  SyntheticCompositionEvent = createSyntheticEvent(CompositionEventInterface),
	  normalizeKey = {
	    Esc: "Escape",
	    Spacebar: " ",
	    Left: "ArrowLeft",
	    Up: "ArrowUp",
	    Right: "ArrowRight",
	    Down: "ArrowDown",
	    Del: "Delete",
	    Win: "OS",
	    Menu: "ContextMenu",
	    Apps: "ContextMenu",
	    Scroll: "ScrollLock",
	    MozPrintableKey: "Unidentified"
	  },
	  translateToKey = {
	    8: "Backspace",
	    9: "Tab",
	    12: "Clear",
	    13: "Enter",
	    16: "Shift",
	    17: "Control",
	    18: "Alt",
	    19: "Pause",
	    20: "CapsLock",
	    27: "Escape",
	    32: " ",
	    33: "PageUp",
	    34: "PageDown",
	    35: "End",
	    36: "Home",
	    37: "ArrowLeft",
	    38: "ArrowUp",
	    39: "ArrowRight",
	    40: "ArrowDown",
	    45: "Insert",
	    46: "Delete",
	    112: "F1",
	    113: "F2",
	    114: "F3",
	    115: "F4",
	    116: "F5",
	    117: "F6",
	    118: "F7",
	    119: "F8",
	    120: "F9",
	    121: "F10",
	    122: "F11",
	    123: "F12",
	    144: "NumLock",
	    145: "ScrollLock",
	    224: "Meta"
	  },
	  modifierKeyToProp = {
	    Alt: "altKey",
	    Control: "ctrlKey",
	    Meta: "metaKey",
	    Shift: "shiftKey"
	  };
	function modifierStateGetter(keyArg) {
	  var nativeEvent = this.nativeEvent;
	  return nativeEvent.getModifierState
	    ? nativeEvent.getModifierState(keyArg)
	    : (keyArg = modifierKeyToProp[keyArg])
	      ? !!nativeEvent[keyArg]
	      : false;
	}
	function getEventModifierState() {
	  return modifierStateGetter;
	}
	var KeyboardEventInterface = assign({}, UIEventInterface, {
	    key: function (nativeEvent) {
	      if (nativeEvent.key) {
	        var key = normalizeKey[nativeEvent.key] || nativeEvent.key;
	        if ("Unidentified" !== key) return key;
	      }
	      return "keypress" === nativeEvent.type
	        ? ((nativeEvent = getEventCharCode(nativeEvent)),
	          13 === nativeEvent ? "Enter" : String.fromCharCode(nativeEvent))
	        : "keydown" === nativeEvent.type || "keyup" === nativeEvent.type
	          ? translateToKey[nativeEvent.keyCode] || "Unidentified"
	          : "";
	    },
	    code: 0,
	    location: 0,
	    ctrlKey: 0,
	    shiftKey: 0,
	    altKey: 0,
	    metaKey: 0,
	    repeat: 0,
	    locale: 0,
	    getModifierState: getEventModifierState,
	    charCode: function (event) {
	      return "keypress" === event.type ? getEventCharCode(event) : 0;
	    },
	    keyCode: function (event) {
	      return "keydown" === event.type || "keyup" === event.type
	        ? event.keyCode
	        : 0;
	    },
	    which: function (event) {
	      return "keypress" === event.type
	        ? getEventCharCode(event)
	        : "keydown" === event.type || "keyup" === event.type
	          ? event.keyCode
	          : 0;
	    }
	  }),
	  SyntheticKeyboardEvent = createSyntheticEvent(KeyboardEventInterface),
	  PointerEventInterface = assign({}, MouseEventInterface, {
	    pointerId: 0,
	    width: 0,
	    height: 0,
	    pressure: 0,
	    tangentialPressure: 0,
	    tiltX: 0,
	    tiltY: 0,
	    twist: 0,
	    pointerType: 0,
	    isPrimary: 0
	  }),
	  SyntheticPointerEvent = createSyntheticEvent(PointerEventInterface),
	  SubmitEventInterface = assign({}, EventInterface, { submitter: 0 }),
	  SyntheticSubmitEvent = createSyntheticEvent(SubmitEventInterface),
	  TouchEventInterface = assign({}, UIEventInterface, {
	    touches: 0,
	    targetTouches: 0,
	    changedTouches: 0,
	    altKey: 0,
	    metaKey: 0,
	    ctrlKey: 0,
	    shiftKey: 0,
	    getModifierState: getEventModifierState
	  }),
	  SyntheticTouchEvent = createSyntheticEvent(TouchEventInterface),
	  TransitionEventInterface = assign({}, EventInterface, {
	    propertyName: 0,
	    elapsedTime: 0,
	    pseudoElement: 0
	  }),
	  SyntheticTransitionEvent = createSyntheticEvent(TransitionEventInterface),
	  WheelEventInterface = assign({}, MouseEventInterface, {
	    deltaX: function (event) {
	      return "deltaX" in event
	        ? event.deltaX
	        : "wheelDeltaX" in event
	          ? -event.wheelDeltaX
	          : 0;
	    },
	    deltaY: function (event) {
	      return "deltaY" in event
	        ? event.deltaY
	        : "wheelDeltaY" in event
	          ? -event.wheelDeltaY
	          : "wheelDelta" in event
	            ? -event.wheelDelta
	            : 0;
	    },
	    deltaZ: 0,
	    deltaMode: 0
	  }),
	  SyntheticWheelEvent = createSyntheticEvent(WheelEventInterface),
	  ToggleEventInterface = assign({}, EventInterface, {
	    newState: 0,
	    oldState: 0,
	    source: 0
	  }),
	  SyntheticToggleEvent = createSyntheticEvent(ToggleEventInterface),
	  END_KEYCODES = [9, 13, 27, 32],
	  canUseCompositionEvent = canUseDOM && "CompositionEvent" in window,
	  documentMode = null;
	canUseDOM &&
	  "documentMode" in document &&
	  (documentMode = document.documentMode);
	var canUseTextInputEvent = canUseDOM && "TextEvent" in window && !documentMode,
	  useFallbackCompositionData =
	    canUseDOM &&
	    (!canUseCompositionEvent ||
	      (documentMode && 8 < documentMode && 11 >= documentMode)),
	  SPACEBAR_CHAR = String.fromCharCode(32),
	  hasSpaceKeypress = false;
	function isFallbackCompositionEnd(domEventName, nativeEvent) {
	  switch (domEventName) {
	    case "keyup":
	      return -1 !== END_KEYCODES.indexOf(nativeEvent.keyCode);
	    case "keydown":
	      return 229 !== nativeEvent.keyCode;
	    case "keypress":
	    case "mousedown":
	    case "focusout":
	      return true;
	    default:
	      return false;
	  }
	}
	function getDataFromCustomEvent(nativeEvent) {
	  nativeEvent = nativeEvent.detail;
	  return "object" === typeof nativeEvent && "data" in nativeEvent
	    ? nativeEvent.data
	    : null;
	}
	var isComposing = false;
	function getNativeBeforeInputChars(domEventName, nativeEvent) {
	  switch (domEventName) {
	    case "compositionend":
	      return getDataFromCustomEvent(nativeEvent);
	    case "keypress":
	      if (32 !== nativeEvent.which) return null;
	      hasSpaceKeypress = true;
	      return SPACEBAR_CHAR;
	    case "textInput":
	      return (
	        (domEventName = nativeEvent.data),
	        domEventName === SPACEBAR_CHAR && hasSpaceKeypress ? null : domEventName
	      );
	    default:
	      return null;
	  }
	}
	function getFallbackBeforeInputChars(domEventName, nativeEvent) {
	  if (isComposing)
	    return "compositionend" === domEventName ||
	      (!canUseCompositionEvent &&
	        isFallbackCompositionEnd(domEventName, nativeEvent))
	      ? ((domEventName = getData()),
	        (fallbackText = startText = root = null),
	        (isComposing = false),
	        domEventName)
	      : null;
	  switch (domEventName) {
	    case "paste":
	      return null;
	    case "keypress":
	      if (
	        !(nativeEvent.ctrlKey || nativeEvent.altKey || nativeEvent.metaKey) ||
	        (nativeEvent.ctrlKey && nativeEvent.altKey)
	      ) {
	        if (nativeEvent.char && 1 < nativeEvent.char.length)
	          return nativeEvent.char;
	        if (nativeEvent.which) return String.fromCharCode(nativeEvent.which);
	      }
	      return null;
	    case "compositionend":
	      return useFallbackCompositionData && "ko" !== nativeEvent.locale
	        ? null
	        : nativeEvent.data;
	    default:
	      return null;
	  }
	}
	var supportedInputTypes = {
	  color: true,
	  date: true,
	  datetime: true,
	  "datetime-local": true,
	  email: true,
	  month: true,
	  number: true,
	  password: true,
	  range: true,
	  search: true,
	  tel: true,
	  text: true,
	  time: true,
	  url: true,
	  week: true
	};
	function isTextInputElement(elem) {
	  var nodeName = elem && elem.nodeName && elem.nodeName.toLowerCase();
	  return "input" === nodeName
	    ? !!supportedInputTypes[elem.type]
	    : "textarea" === nodeName
	      ? true
	      : false;
	}
	function createAndAccumulateChangeEvent(
	  dispatchQueue,
	  inst,
	  nativeEvent,
	  target
	) {
	  restoreTarget
	    ? restoreQueue
	      ? restoreQueue.push(target)
	      : (restoreQueue = [target])
	    : (restoreTarget = target);
	  inst = accumulateTwoPhaseListeners(inst, "onChange");
	  0 < inst.length &&
	    ((nativeEvent = new SyntheticEvent(
	      "onChange",
	      "change",
	      null,
	      nativeEvent,
	      target
	    )),
	    dispatchQueue.push({ event: nativeEvent, listeners: inst }));
	}
	var activeElement$1 = null,
	  activeElementInst$1 = null;
	function runEventInBatch(dispatchQueue) {
	  processDispatchQueue(dispatchQueue, 0);
	}
	function getInstIfValueChanged(targetInst) {
	  var targetNode = getNodeFromInstance(targetInst);
	  if (updateValueIfChanged(targetNode)) return targetInst;
	}
	function getTargetInstForChangeEvent(domEventName, targetInst) {
	  if ("change" === domEventName) return targetInst;
	}
	var isInputEventSupported = false;
	if (canUseDOM) {
	  var JSCompiler_inline_result$jscomp$318;
	  if (canUseDOM) {
	    var isSupported$jscomp$inline_474 = "oninput" in document;
	    if (!isSupported$jscomp$inline_474) {
	      var element$jscomp$inline_475 = document.createElement("div");
	      element$jscomp$inline_475.setAttribute("oninput", "return;");
	      isSupported$jscomp$inline_474 =
	        "function" === typeof element$jscomp$inline_475.oninput;
	    }
	    JSCompiler_inline_result$jscomp$318 = isSupported$jscomp$inline_474;
	  } else JSCompiler_inline_result$jscomp$318 = false;
	  isInputEventSupported =
	    JSCompiler_inline_result$jscomp$318 &&
	    (!document.documentMode || 9 < document.documentMode);
	}
	function stopWatchingForValueChange() {
	  activeElement$1 &&
	    (activeElement$1.detachEvent("onpropertychange", handlePropertyChange),
	    (activeElementInst$1 = activeElement$1 = null));
	}
	function handlePropertyChange(nativeEvent) {
	  if (
	    "value" === nativeEvent.propertyName &&
	    getInstIfValueChanged(activeElementInst$1)
	  ) {
	    var dispatchQueue = [];
	    createAndAccumulateChangeEvent(
	      dispatchQueue,
	      activeElementInst$1,
	      nativeEvent,
	      getEventTarget(nativeEvent)
	    );
	    batchedUpdates$1(runEventInBatch, dispatchQueue);
	  }
	}
	function handleEventsForInputEventPolyfill(domEventName, target, targetInst) {
	  "focusin" === domEventName
	    ? (stopWatchingForValueChange(),
	      (activeElement$1 = target),
	      (activeElementInst$1 = targetInst),
	      activeElement$1.attachEvent("onpropertychange", handlePropertyChange))
	    : "focusout" === domEventName && stopWatchingForValueChange();
	}
	function getTargetInstForInputEventPolyfill(domEventName) {
	  if (
	    "selectionchange" === domEventName ||
	    "keyup" === domEventName ||
	    "keydown" === domEventName
	  )
	    return getInstIfValueChanged(activeElementInst$1);
	}
	function getTargetInstForClickEvent(domEventName, targetInst) {
	  if ("click" === domEventName) return getInstIfValueChanged(targetInst);
	}
	function getTargetInstForInputOrChangeEvent(domEventName, targetInst) {
	  if ("input" === domEventName || "change" === domEventName)
	    return getInstIfValueChanged(targetInst);
	}
	function is(x, y) {
	  return (x === y && (0 !== x || 1 / x === 1 / y)) || (x !== x && y !== y);
	}
	var objectIs = "function" === typeof Object.is ? Object.is : is;
	function shallowEqual(objA, objB) {
	  if (objectIs(objA, objB)) return true;
	  if (
	    "object" !== typeof objA ||
	    null === objA ||
	    "object" !== typeof objB ||
	    null === objB
	  )
	    return false;
	  var keysA = Object.keys(objA),
	    keysB = Object.keys(objB);
	  if (keysA.length !== keysB.length) return false;
	  for (keysB = 0; keysB < keysA.length; keysB++) {
	    var currentKey = keysA[keysB];
	    if (
	      !hasOwnProperty.call(objB, currentKey) ||
	      !objectIs(objA[currentKey], objB[currentKey])
	    )
	      return false;
	  }
	  return true;
	}
	function getActiveElement(doc) {
	  doc = doc || ("undefined" !== typeof document ? document : void 0);
	  if ("undefined" === typeof doc) return null;
	  try {
	    return doc.activeElement || doc.body;
	  } catch (e$20) {
	    return doc.body;
	  }
	}
	function getLeafNode(node) {
	  for (; node && node.firstChild; ) node = node.firstChild;
	  return node;
	}
	function getNodeForCharacterOffset(root, offset) {
	  var node = getLeafNode(root);
	  root = 0;
	  for (var nodeEnd; node; ) {
	    if (3 === node.nodeType) {
	      nodeEnd = root + node.textContent.length;
	      if (root <= offset && nodeEnd >= offset)
	        return { node: node, offset: offset - root };
	      root = nodeEnd;
	    }
	    a: {
	      for (; node; ) {
	        if (node.nextSibling) {
	          node = node.nextSibling;
	          break a;
	        }
	        node = node.parentNode;
	      }
	      node = void 0;
	    }
	    node = getLeafNode(node);
	  }
	}
	function containsNode(outerNode, innerNode) {
	  return outerNode && innerNode
	    ? outerNode === innerNode
	      ? true
	      : outerNode && 3 === outerNode.nodeType
	        ? false
	        : innerNode && 3 === innerNode.nodeType
	          ? containsNode(outerNode, innerNode.parentNode)
	          : "contains" in outerNode
	            ? outerNode.contains(innerNode)
	            : outerNode.compareDocumentPosition
	              ? !!(outerNode.compareDocumentPosition(innerNode) & 16)
	              : false
	    : false;
	}
	function getActiveElementDeep(containerInfo) {
	  containerInfo =
	    null != containerInfo &&
	    null != containerInfo.ownerDocument &&
	    null != containerInfo.ownerDocument.defaultView
	      ? containerInfo.ownerDocument.defaultView
	      : window;
	  for (
	    var element = getActiveElement(containerInfo.document);
	    element instanceof containerInfo.HTMLIFrameElement;

	  ) {
	    try {
	      var JSCompiler_inline_result =
	        "string" === typeof element.contentWindow.location.href;
	    } catch (err) {
	      JSCompiler_inline_result = false;
	    }
	    if (JSCompiler_inline_result) containerInfo = element.contentWindow;
	    else break;
	    element = getActiveElement(containerInfo.document);
	  }
	  return element;
	}
	function hasSelectionCapabilities(elem) {
	  var nodeName = elem && elem.nodeName && elem.nodeName.toLowerCase();
	  return (
	    nodeName &&
	    (("input" === nodeName &&
	      ("text" === elem.type ||
	        "search" === elem.type ||
	        "tel" === elem.type ||
	        "url" === elem.type ||
	        "password" === elem.type)) ||
	      "textarea" === nodeName ||
	      "true" === elem.contentEditable)
	  );
	}
	var skipSelectionChangeEvent =
	    canUseDOM && "documentMode" in document && 11 >= document.documentMode,
	  activeElement = null,
	  activeElementInst = null,
	  lastSelection = null,
	  mouseDown = false;
	function constructSelectEvent(dispatchQueue, nativeEvent, nativeEventTarget) {
	  var doc =
	    nativeEventTarget.window === nativeEventTarget
	      ? nativeEventTarget.document
	      : 9 === nativeEventTarget.nodeType
	        ? nativeEventTarget
	        : nativeEventTarget.ownerDocument;
	  mouseDown ||
	    null == activeElement ||
	    activeElement !== getActiveElement(doc) ||
	    ((doc = activeElement),
	    "selectionStart" in doc && hasSelectionCapabilities(doc)
	      ? (doc = { start: doc.selectionStart, end: doc.selectionEnd })
	      : ((doc = (
	          (doc.ownerDocument && doc.ownerDocument.defaultView) ||
	          window
	        ).getSelection()),
	        (doc = {
	          anchorNode: doc.anchorNode,
	          anchorOffset: doc.anchorOffset,
	          focusNode: doc.focusNode,
	          focusOffset: doc.focusOffset
	        })),
	    (lastSelection && shallowEqual(lastSelection, doc)) ||
	      ((lastSelection = doc),
	      (doc = accumulateTwoPhaseListeners(activeElementInst, "onSelect")),
	      0 < doc.length &&
	        ((nativeEvent = new SyntheticEvent(
	          "onSelect",
	          "select",
	          null,
	          nativeEvent,
	          nativeEventTarget
	        )),
	        dispatchQueue.push({ event: nativeEvent, listeners: doc }),
	        (nativeEvent.target = activeElement))));
	}
	function makePrefixMap(styleProp, eventName) {
	  var prefixes = {};
	  prefixes[styleProp.toLowerCase()] = eventName.toLowerCase();
	  prefixes["Webkit" + styleProp] = "webkit" + eventName;
	  prefixes["Moz" + styleProp] = "moz" + eventName;
	  return prefixes;
	}
	var vendorPrefixes = {
	    animationend: makePrefixMap("Animation", "AnimationEnd"),
	    animationiteration: makePrefixMap("Animation", "AnimationIteration"),
	    animationstart: makePrefixMap("Animation", "AnimationStart"),
	    transitionrun: makePrefixMap("Transition", "TransitionRun"),
	    transitionstart: makePrefixMap("Transition", "TransitionStart"),
	    transitioncancel: makePrefixMap("Transition", "TransitionCancel"),
	    transitionend: makePrefixMap("Transition", "TransitionEnd")
	  },
	  prefixedEventNames = {},
	  style = {};
	canUseDOM &&
	  ((style = document.createElement("div").style),
	  "AnimationEvent" in window ||
	    (delete vendorPrefixes.animationend.animation,
	    delete vendorPrefixes.animationiteration.animation,
	    delete vendorPrefixes.animationstart.animation),
	  "TransitionEvent" in window ||
	    delete vendorPrefixes.transitionend.transition);
	function getVendorPrefixedEventName(eventName) {
	  if (prefixedEventNames[eventName]) return prefixedEventNames[eventName];
	  if (!vendorPrefixes[eventName]) return eventName;
	  var prefixMap = vendorPrefixes[eventName],
	    styleProp;
	  for (styleProp in prefixMap)
	    if (prefixMap.hasOwnProperty(styleProp) && styleProp in style)
	      return (prefixedEventNames[eventName] = prefixMap[styleProp]);
	  return eventName;
	}
	var ANIMATION_END = getVendorPrefixedEventName("animationend"),
	  ANIMATION_ITERATION = getVendorPrefixedEventName("animationiteration"),
	  ANIMATION_START = getVendorPrefixedEventName("animationstart"),
	  TRANSITION_RUN = getVendorPrefixedEventName("transitionrun"),
	  TRANSITION_START = getVendorPrefixedEventName("transitionstart"),
	  TRANSITION_CANCEL = getVendorPrefixedEventName("transitioncancel"),
	  TRANSITION_END = getVendorPrefixedEventName("transitionend"),
	  topLevelEventsToReactNames = new Map(),
	  simpleEventPluginEvents =
	    "abort auxClick beforeToggle cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error fullscreenChange fullscreenError gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(
	      " "
	    );
	simpleEventPluginEvents.push("scrollEnd");
	function registerSimpleEvent(domEventName, reactName) {
	  topLevelEventsToReactNames.set(domEventName, reactName);
	  registerTwoPhaseEvent(reactName, [domEventName]);
	}
	var globalClientIdCounter$1 = 0;
	function getViewTransitionName(props, instance) {
	  if (null != props.name && "auto" !== props.name) return props.name;
	  if (null !== instance.autoName) return instance.autoName;
	  props = pendingEffectsRoot.identifierPrefix;
	  var globalClientId = globalClientIdCounter$1++;
	  props = "_" + props + "t_" + globalClientId.toString(32) + "_";
	  return (instance.autoName = props);
	}
	function getClassNameByType(classByType) {
	  if (null == classByType || "string" === typeof classByType)
	    return classByType;
	  var className = null,
	    activeTypes = pendingTransitionTypes;
	  if (null !== activeTypes)
	    for (var i = 0; i < activeTypes.length; i++) {
	      var match = classByType[activeTypes[i]];
	      if (null != match) {
	        if ("none" === match) return "none";
	        className = null == className ? match : className + (" " + match);
	      }
	    }
	  return null == className ? classByType.default : className;
	}
	function getViewTransitionClassName(defaultClass, eventClass) {
	  defaultClass = getClassNameByType(defaultClass);
	  eventClass = getClassNameByType(eventClass);
	  return null == eventClass
	    ? "auto" === defaultClass
	      ? null
	      : defaultClass
	    : "auto" === eventClass
	      ? null
	      : eventClass;
	}
	var reportGlobalError =
	    "function" === typeof reportError
	      ? reportError
	      : function (error) {
	          if (
	            "object" === typeof window &&
	            "function" === typeof window.ErrorEvent
	          ) {
	            var event = new window.ErrorEvent("error", {
	              bubbles: true,
	              cancelable: true,
	              message:
	                "object" === typeof error &&
	                null !== error &&
	                "string" === typeof error.message
	                  ? String(error.message)
	                  : String(error),
	              error: error
	            });
	            if (!window.dispatchEvent(event)) return;
	          } else if (
	            "object" === typeof process &&
	            "function" === typeof process.emit
	          ) {
	            process.emit("uncaughtException", error);
	            return;
	          }
	          console.error(error);
	        },
	  concurrentQueues = [],
	  concurrentQueuesIndex = 0,
	  concurrentlyUpdatedLanes = 0;
	function finishQueueingConcurrentUpdates() {
	  for (
	    var endIndex = concurrentQueuesIndex,
	      i = (concurrentlyUpdatedLanes = concurrentQueuesIndex = 0);
	    i < endIndex;

	  ) {
	    var fiber = concurrentQueues[i];
	    concurrentQueues[i++] = null;
	    var queue = concurrentQueues[i];
	    concurrentQueues[i++] = null;
	    var update = concurrentQueues[i];
	    concurrentQueues[i++] = null;
	    var lane = concurrentQueues[i];
	    concurrentQueues[i++] = null;
	    if (null !== queue && null !== update) {
	      var pending = queue.pending;
	      null === pending
	        ? (update.next = update)
	        : ((update.next = pending.next), (pending.next = update));
	      queue.pending = update;
	    }
	    0 !== lane && markUpdateLaneFromFiberToRoot(fiber, update, lane);
	  }
	}
	function enqueueUpdate$1(fiber, queue, update, lane) {
	  concurrentQueues[concurrentQueuesIndex++] = fiber;
	  concurrentQueues[concurrentQueuesIndex++] = queue;
	  concurrentQueues[concurrentQueuesIndex++] = update;
	  concurrentQueues[concurrentQueuesIndex++] = lane;
	  concurrentlyUpdatedLanes |= lane;
	  fiber.lanes |= lane;
	  fiber = fiber.alternate;
	  null !== fiber && (fiber.lanes |= lane);
	}
	function enqueueConcurrentHookUpdate(fiber, queue, update, lane) {
	  enqueueUpdate$1(fiber, queue, update, lane);
	  return getRootForUpdatedFiber(fiber);
	}
	function enqueueConcurrentRenderForLane(fiber, lane) {
	  enqueueUpdate$1(fiber, null, null, lane);
	  return getRootForUpdatedFiber(fiber);
	}
	function markUpdateLaneFromFiberToRoot(sourceFiber, update, lane) {
	  sourceFiber.lanes |= lane;
	  var alternate = sourceFiber.alternate;
	  null !== alternate && (alternate.lanes |= lane);
	  for (var isHidden = false, parent = sourceFiber.return; null !== parent; )
	    (parent.childLanes |= lane),
	      (alternate = parent.alternate),
	      null !== alternate && (alternate.childLanes |= lane),
	      22 === parent.tag &&
	        ((sourceFiber = parent.stateNode),
	        null === sourceFiber || sourceFiber._visibility & 1 || (isHidden = true)),
	      (sourceFiber = parent),
	      (parent = parent.return);
	  return 3 === sourceFiber.tag
	    ? ((parent = sourceFiber.stateNode),
	      isHidden &&
	        null !== update &&
	        ((isHidden = 31 - clz32(lane)),
	        (sourceFiber = parent.hiddenUpdates),
	        (alternate = sourceFiber[isHidden]),
	        null === alternate
	          ? (sourceFiber[isHidden] = [update])
	          : alternate.push(update),
	        (update.lane = lane | 536870912)),
	      parent)
	    : null;
	}
	function getRootForUpdatedFiber(sourceFiber) {
	  if (50 < nestedUpdateCount)
	    throw (
	      ((nestedUpdateCount = 0),
	      (rootWithNestedUpdates = null),
	      Error(formatProdErrorMessage(185)))
	    );
	  for (var parent = sourceFiber.return; null !== parent; )
	    (sourceFiber = parent), (parent = sourceFiber.return);
	  return 3 === sourceFiber.tag ? sourceFiber.stateNode : null;
	}
	var emptyContextObject = {};
	function FiberNode(tag, pendingProps, key, mode) {
	  this.tag = tag;
	  this.key = key;
	  this.sibling =
	    this.child =
	    this.return =
	    this.stateNode =
	    this.type =
	    this.elementType =
	      null;
	  this.index = 0;
	  this.refCleanup = this.ref = null;
	  this.pendingProps = pendingProps;
	  this.dependencies =
	    this.memoizedState =
	    this.updateQueue =
	    this.memoizedProps =
	      null;
	  this.mode = mode;
	  this.subtreeFlags = this.flags = 0;
	  this.deletions = null;
	  this.childLanes = this.lanes = 0;
	  this.alternate = null;
	}
	function createFiberImplClass(tag, pendingProps, key, mode) {
	  return new FiberNode(tag, pendingProps, key, mode);
	}
	function shouldConstruct(Component) {
	  Component = Component.prototype;
	  return !(!Component || !Component.isReactComponent);
	}
	function createWorkInProgress(current, pendingProps) {
	  var workInProgress = current.alternate;
	  null === workInProgress
	    ? ((workInProgress = createFiberImplClass(
	        current.tag,
	        pendingProps,
	        current.key,
	        current.mode
	      )),
	      (workInProgress.elementType = current.elementType),
	      (workInProgress.type = current.type),
	      (workInProgress.stateNode = current.stateNode),
	      (workInProgress.alternate = current),
	      (current.alternate = workInProgress))
	    : ((workInProgress.pendingProps = pendingProps),
	      (workInProgress.type = current.type),
	      (workInProgress.flags = 0),
	      (workInProgress.subtreeFlags = 0),
	      (workInProgress.deletions = null));
	  workInProgress.flags = current.flags & 1206910976;
	  workInProgress.childLanes = current.childLanes;
	  workInProgress.lanes = current.lanes;
	  workInProgress.child = current.child;
	  workInProgress.memoizedProps = current.memoizedProps;
	  workInProgress.memoizedState = current.memoizedState;
	  workInProgress.updateQueue = current.updateQueue;
	  pendingProps = current.dependencies;
	  workInProgress.dependencies =
	    null === pendingProps
	      ? null
	      : { lanes: pendingProps.lanes, firstContext: pendingProps.firstContext };
	  workInProgress.sibling = current.sibling;
	  workInProgress.index = current.index;
	  workInProgress.ref = current.ref;
	  workInProgress.refCleanup = current.refCleanup;
	  return workInProgress;
	}
	function resetWorkInProgress(workInProgress, renderLanes) {
	  workInProgress.flags &= 1206910978;
	  var current = workInProgress.alternate;
	  null === current
	    ? ((workInProgress.childLanes = 0),
	      (workInProgress.lanes = renderLanes),
	      (workInProgress.child = null),
	      (workInProgress.subtreeFlags = 0),
	      (workInProgress.memoizedProps = null),
	      (workInProgress.memoizedState = null),
	      (workInProgress.updateQueue = null),
	      (workInProgress.dependencies = null),
	      (workInProgress.stateNode = null))
	    : ((workInProgress.childLanes = current.childLanes),
	      (workInProgress.lanes = current.lanes),
	      (workInProgress.child = current.child),
	      (workInProgress.subtreeFlags = 0),
	      (workInProgress.deletions = null),
	      (workInProgress.memoizedProps = current.memoizedProps),
	      (workInProgress.memoizedState = current.memoizedState),
	      (workInProgress.updateQueue = current.updateQueue),
	      (workInProgress.type = current.type),
	      (renderLanes = current.dependencies),
	      (workInProgress.dependencies =
	        null === renderLanes
	          ? null
	          : {
	              lanes: renderLanes.lanes,
	              firstContext: renderLanes.firstContext
	            }));
	  return workInProgress;
	}
	function createFiberFromTypeAndProps(
	  type,
	  key,
	  pendingProps,
	  owner,
	  mode,
	  lanes
	) {
	  var fiberTag = 0;
	  owner = type;
	  if ("function" === typeof owner) shouldConstruct(owner) && (fiberTag = 1);
	  else if ("string" === typeof owner)
	    fiberTag = isHostHoistableType(
	      type,
	      pendingProps,
	      contextStackCursor.current
	    )
	      ? 26
	      : "html" === type || "head" === type || "body" === type
	        ? 27
	        : 5;
	  else
	    a: switch (owner) {
	      case REACT_ACTIVITY_TYPE:
	        return (
	          (type = createFiberImplClass(31, pendingProps, key, mode)),
	          (type.elementType = REACT_ACTIVITY_TYPE),
	          (type.lanes = lanes),
	          type
	        );
	      case REACT_FRAGMENT_TYPE:
	        return createFiberFromFragment(pendingProps.children, mode, lanes, key);
	      case REACT_STRICT_MODE_TYPE:
	        fiberTag = 8;
	        mode |= 24;
	        break;
	      case REACT_PROFILER_TYPE:
	        return (
	          (type = createFiberImplClass(12, pendingProps, key, mode | 2)),
	          (type.elementType = REACT_PROFILER_TYPE),
	          (type.lanes = lanes),
	          type
	        );
	      case REACT_SUSPENSE_TYPE:
	        return (
	          (type = createFiberImplClass(13, pendingProps, key, mode)),
	          (type.elementType = REACT_SUSPENSE_TYPE),
	          (type.lanes = lanes),
	          type
	        );
	      case REACT_SUSPENSE_LIST_TYPE:
	        return (
	          (type = createFiberImplClass(19, pendingProps, key, mode)),
	          (type.elementType = REACT_SUSPENSE_LIST_TYPE),
	          (type.lanes = lanes),
	          type
	        );
	      case REACT_LEGACY_HIDDEN_TYPE:
	      case REACT_VIEW_TRANSITION_TYPE:
	        return (
	          (type = mode | 32),
	          (type = createFiberImplClass(30, pendingProps, key, type)),
	          (type.elementType = REACT_VIEW_TRANSITION_TYPE),
	          (type.lanes = lanes),
	          (type.stateNode = {
	            autoName: null,
	            paired: null,
	            clones: null,
	            ref: null
	          }),
	          type
	        );
	      default:
	        if ("object" === typeof owner && null !== owner)
	          switch (owner.$$typeof) {
	            case REACT_CONTEXT_TYPE:
	              fiberTag = 10;
	              break a;
	            case REACT_CONSUMER_TYPE:
	              fiberTag = 9;
	              break a;
	            case REACT_FORWARD_REF_TYPE:
	              fiberTag = 11;
	              break a;
	            case REACT_MEMO_TYPE:
	              fiberTag = 14;
	              break a;
	            case REACT_LAZY_TYPE:
	              fiberTag = 16;
	              owner = null;
	              break a;
	          }
	        fiberTag = 29;
	        pendingProps = Error(
	          formatProdErrorMessage(130, null === type ? "null" : typeof type, "")
	        );
	        owner = null;
	    }
	  key = createFiberImplClass(fiberTag, pendingProps, key, mode);
	  key.elementType = type;
	  key.type = owner;
	  key.lanes = lanes;
	  return key;
	}
	function createFiberFromFragment(elements, mode, lanes, key) {
	  elements = createFiberImplClass(7, elements, key, mode);
	  elements.lanes = lanes;
	  return elements;
	}
	function createFiberFromText(content, mode, lanes) {
	  content = createFiberImplClass(6, content, null, mode);
	  content.lanes = lanes;
	  return content;
	}
	function createFiberFromDehydratedFragment(dehydratedNode) {
	  var fiber = createFiberImplClass(18, null, null, 0);
	  fiber.stateNode = dehydratedNode;
	  return fiber;
	}
	function createFiberFromPortal(portal, mode, lanes) {
	  mode = createFiberImplClass(
	    4,
	    null !== portal.children ? portal.children : [],
	    portal.key,
	    mode
	  );
	  mode.lanes = lanes;
	  mode.stateNode = {
	    containerInfo: portal.containerInfo,
	    pendingChildren: null,
	    implementation: portal.implementation
	  };
	  return mode;
	}
	var CapturedStacks = new WeakMap();
	function createCapturedValueAtFiber(value, source) {
	  if ("object" === typeof value && null !== value) {
	    var existing = CapturedStacks.get(value);
	    if (void 0 !== existing) return existing;
	    source = {
	      value: value,
	      source: source,
	      stack: getStackByFiberInDevAndProd(source)
	    };
	    CapturedStacks.set(value, source);
	    return source;
	  }
	  return {
	    value: value,
	    source: source,
	    stack: getStackByFiberInDevAndProd(source)
	  };
	}
	var forkStack = [],
	  forkStackIndex = 0,
	  treeForkProvider = null,
	  treeForkCount = 0,
	  idStack = [],
	  idStackIndex = 0,
	  treeContextProvider = null,
	  treeContextId = 1,
	  treeContextOverflow = "";
	function pushTreeFork(workInProgress, totalChildren) {
	  forkStack[forkStackIndex++] = treeForkCount;
	  forkStack[forkStackIndex++] = treeForkProvider;
	  treeForkProvider = workInProgress;
	  treeForkCount = totalChildren;
	}
	function pushTreeId(workInProgress, totalChildren, index) {
	  idStack[idStackIndex++] = treeContextId;
	  idStack[idStackIndex++] = treeContextOverflow;
	  idStack[idStackIndex++] = treeContextProvider;
	  treeContextProvider = workInProgress;
	  var baseIdWithLeadingBit = treeContextId;
	  workInProgress = treeContextOverflow;
	  var baseLength = 32 - clz32(baseIdWithLeadingBit) - 1;
	  baseIdWithLeadingBit &= ~(1 << baseLength);
	  index += 1;
	  var length = 32 - clz32(totalChildren) + baseLength;
	  if (30 < length) {
	    var numberOfOverflowBits = baseLength - (baseLength % 5);
	    length = (
	      baseIdWithLeadingBit &
	      ((1 << numberOfOverflowBits) - 1)
	    ).toString(32);
	    baseIdWithLeadingBit >>= numberOfOverflowBits;
	    baseLength -= numberOfOverflowBits;
	    treeContextId =
	      (1 << (32 - clz32(totalChildren) + baseLength)) |
	      (index << baseLength) |
	      baseIdWithLeadingBit;
	    treeContextOverflow = length + workInProgress;
	  } else
	    (treeContextId =
	      (1 << length) | (index << baseLength) | baseIdWithLeadingBit),
	      (treeContextOverflow = workInProgress);
	}
	function pushMaterializedTreeId(workInProgress) {
	  null !== workInProgress.return &&
	    (pushTreeFork(workInProgress, 1), pushTreeId(workInProgress, 1, 0));
	}
	function popTreeContext(workInProgress) {
	  for (; workInProgress === treeForkProvider; )
	    (treeForkProvider = forkStack[--forkStackIndex]),
	      (forkStack[forkStackIndex] = null),
	      (treeForkCount = forkStack[--forkStackIndex]),
	      (forkStack[forkStackIndex] = null);
	  for (; workInProgress === treeContextProvider; )
	    (treeContextProvider = idStack[--idStackIndex]),
	      (idStack[idStackIndex] = null),
	      (treeContextOverflow = idStack[--idStackIndex]),
	      (idStack[idStackIndex] = null),
	      (treeContextId = idStack[--idStackIndex]),
	      (idStack[idStackIndex] = null);
	}
	function restoreSuspendedTreeContext(workInProgress, suspendedContext) {
	  idStack[idStackIndex++] = treeContextId;
	  idStack[idStackIndex++] = treeContextOverflow;
	  idStack[idStackIndex++] = treeContextProvider;
	  treeContextId = suspendedContext.id;
	  treeContextOverflow = suspendedContext.overflow;
	  treeContextProvider = workInProgress;
	}
	var hydrationParentFiber = null,
	  nextHydratableInstance = null,
	  isHydrating = false,
	  hydrationErrors = null,
	  rootOrSingletonContext = false,
	  HydrationMismatchException = Error(formatProdErrorMessage(519));
	function throwOnHydrationMismatch(fiber) {
	  var error = Error(
	    formatProdErrorMessage(
	      418,
	      1 < arguments.length && void 0 !== arguments[1] && arguments[1]
	        ? "text"
	        : "HTML",
	      ""
	    )
	  );
	  queueHydrationError(createCapturedValueAtFiber(error, fiber));
	  throw HydrationMismatchException;
	}
	function prepareToHydrateHostInstance(fiber) {
	  var instance = fiber.stateNode,
	    type = fiber.type,
	    props = fiber.memoizedProps;
	  instance[internalInstanceKey] = fiber;
	  instance[internalPropsKey] = props;
	  switch (type) {
	    case "dialog":
	      listenToNonDelegatedEvent("cancel", instance);
	      listenToNonDelegatedEvent("close", instance);
	      break;
	    case "iframe":
	    case "object":
	    case "embed":
	      listenToNonDelegatedEvent("load", instance);
	      break;
	    case "video":
	    case "audio":
	      for (type = 0; type < mediaEventTypes.length; type++)
	        listenToNonDelegatedEvent(mediaEventTypes[type], instance);
	      break;
	    case "source":
	      listenToNonDelegatedEvent("error", instance);
	      break;
	    case "img":
	    case "image":
	    case "link":
	      listenToNonDelegatedEvent("error", instance);
	      listenToNonDelegatedEvent("load", instance);
	      break;
	    case "details":
	      listenToNonDelegatedEvent("toggle", instance);
	      break;
	    case "input":
	      listenToNonDelegatedEvent("invalid", instance);
	      initInput(
	        instance,
	        props.value,
	        props.defaultValue,
	        props.checked,
	        props.defaultChecked,
	        props.type,
	        props.name,
	        true
	      );
	      break;
	    case "select":
	      listenToNonDelegatedEvent("invalid", instance);
	      break;
	    case "textarea":
	      listenToNonDelegatedEvent("invalid", instance),
	        initTextarea(instance, props.value, props.defaultValue, props.children);
	  }
	  type = props.children;
	  ("string" !== typeof type &&
	    "number" !== typeof type &&
	    "bigint" !== typeof type) ||
	  instance.textContent === "" + type ||
	  true === props.suppressHydrationWarning ||
	  checkForUnmatchedText(instance.textContent, type)
	    ? (null != props.popover &&
	        (listenToNonDelegatedEvent("beforetoggle", instance),
	        listenToNonDelegatedEvent("toggle", instance)),
	      null != props.onScroll && listenToNonDelegatedEvent("scroll", instance),
	      null != props.onScrollEnd &&
	        listenToNonDelegatedEvent("scrollend", instance),
	      null != props.onClick && (instance.onclick = noop$1),
	      (instance = true))
	    : (instance = false);
	  instance || throwOnHydrationMismatch(fiber, true);
	}
	function popToNextHostParent(fiber) {
	  for (hydrationParentFiber = fiber.return; hydrationParentFiber; )
	    switch (hydrationParentFiber.tag) {
	      case 5:
	      case 31:
	      case 13:
	        rootOrSingletonContext = false;
	        return;
	      case 27:
	      case 3:
	        rootOrSingletonContext = true;
	        return;
	      default:
	        hydrationParentFiber = hydrationParentFiber.return;
	    }
	}
	function popHydrationState(fiber) {
	  if (fiber !== hydrationParentFiber) return false;
	  if (!isHydrating) return popToNextHostParent(fiber), (isHydrating = true), false;
	  var tag = fiber.tag,
	    JSCompiler_temp;
	  if ((JSCompiler_temp = 3 !== tag && 27 !== tag)) {
	    if ((JSCompiler_temp = 5 === tag))
	      (JSCompiler_temp = fiber.type),
	        (JSCompiler_temp =
	          !("form" !== JSCompiler_temp && "button" !== JSCompiler_temp) ||
	          shouldSetTextContent(fiber.type, fiber.memoizedProps));
	    JSCompiler_temp = !JSCompiler_temp;
	  }
	  JSCompiler_temp && nextHydratableInstance && throwOnHydrationMismatch(fiber);
	  popToNextHostParent(fiber);
	  if (13 === tag) {
	    fiber = fiber.memoizedState;
	    fiber = null !== fiber ? fiber.dehydrated : null;
	    if (!fiber) throw Error(formatProdErrorMessage(317));
	    nextHydratableInstance =
	      getNextHydratableInstanceAfterHydrationBoundary(fiber);
	  } else if (31 === tag) {
	    fiber = fiber.memoizedState;
	    fiber = null !== fiber ? fiber.dehydrated : null;
	    if (!fiber) throw Error(formatProdErrorMessage(317));
	    nextHydratableInstance =
	      getNextHydratableInstanceAfterHydrationBoundary(fiber);
	  } else
	    27 === tag
	      ? ((tag = nextHydratableInstance),
	        isSingletonScope(fiber.type)
	          ? ((fiber = previousHydratableOnEnteringScopedSingleton),
	            (previousHydratableOnEnteringScopedSingleton = null),
	            (nextHydratableInstance = fiber))
	          : (nextHydratableInstance = tag))
	      : (nextHydratableInstance = hydrationParentFiber
	          ? getNextHydratable(fiber.stateNode.nextSibling)
	          : null);
	  return true;
	}
	function resetHydrationState() {
	  nextHydratableInstance = hydrationParentFiber = null;
	  isHydrating = false;
	}
	function upgradeHydrationErrorsToRecoverable() {
	  var queuedErrors = hydrationErrors;
	  null !== queuedErrors &&
	    (null === workInProgressRootRecoverableErrors
	      ? (workInProgressRootRecoverableErrors = queuedErrors)
	      : workInProgressRootRecoverableErrors.push.apply(
	          workInProgressRootRecoverableErrors,
	          queuedErrors
	        ),
	    (hydrationErrors = null));
	  return queuedErrors;
	}
	function queueHydrationError(error) {
	  null === hydrationErrors
	    ? (hydrationErrors = [error])
	    : hydrationErrors.push(error);
	}
	var valueCursor = createCursor(null),
	  currentlyRenderingFiber$1 = null,
	  lastContextDependency = null;
	function pushProvider(providerFiber, context, nextValue) {
	  push(valueCursor, context._currentValue);
	  context._currentValue = nextValue;
	}
	function popProvider(context) {
	  context._currentValue = valueCursor.current;
	  pop(valueCursor);
	}
	function scheduleContextWorkOnParentPath(parent, renderLanes, propagationRoot) {
	  for (; null !== parent; ) {
	    var alternate = parent.alternate;
	    (parent.childLanes & renderLanes) !== renderLanes
	      ? ((parent.childLanes |= renderLanes),
	        null !== alternate && (alternate.childLanes |= renderLanes))
	      : null !== alternate &&
	        (alternate.childLanes & renderLanes) !== renderLanes &&
	        (alternate.childLanes |= renderLanes);
	    if (parent === propagationRoot) break;
	    parent = parent.return;
	  }
	}
	function propagateContextChanges(
	  workInProgress,
	  contexts,
	  renderLanes,
	  forcePropagateEntireTree
	) {
	  var fiber = workInProgress.child;
	  null !== fiber && (fiber.return = workInProgress);
	  for (; null !== fiber; ) {
	    var list = fiber.dependencies;
	    if (null !== list) {
	      var nextFiber = fiber.child;
	      list = list.firstContext;
	      a: for (; null !== list; ) {
	        var dependency = list;
	        list = fiber;
	        for (var i = 0; i < contexts.length; i++)
	          if (dependency.context === contexts[i]) {
	            list.lanes |= renderLanes;
	            dependency = list.alternate;
	            null !== dependency && (dependency.lanes |= renderLanes);
	            scheduleContextWorkOnParentPath(
	              list.return,
	              renderLanes,
	              workInProgress
	            );
	            forcePropagateEntireTree || (nextFiber = null);
	            break a;
	          }
	        list = dependency.next;
	      }
	    } else if (18 === fiber.tag) {
	      nextFiber = fiber.return;
	      if (null === nextFiber) throw Error(formatProdErrorMessage(341));
	      nextFiber.lanes |= renderLanes;
	      list = nextFiber.alternate;
	      null !== list && (list.lanes |= renderLanes);
	      scheduleContextWorkOnParentPath(nextFiber, renderLanes, workInProgress);
	      nextFiber = null;
	    } else
	      13 === fiber.tag &&
	      null !== fiber.memoizedState &&
	      null === fiber.memoizedState.dehydrated
	        ? ((fiber.lanes |= renderLanes),
	          (nextFiber = fiber.alternate),
	          null !== nextFiber && (nextFiber.lanes |= renderLanes),
	          scheduleContextWorkOnParentPath(
	            fiber.return,
	            renderLanes,
	            workInProgress
	          ),
	          (nextFiber = fiber.child),
	          (nextFiber = null !== nextFiber ? nextFiber.sibling : null))
	        : (nextFiber = fiber.child);
	    if (null !== nextFiber) nextFiber.return = fiber;
	    else
	      for (nextFiber = fiber; null !== nextFiber; ) {
	        if (nextFiber === workInProgress) {
	          nextFiber = null;
	          break;
	        }
	        fiber = nextFiber.sibling;
	        if (null !== fiber) {
	          fiber.return = nextFiber.return;
	          nextFiber = fiber;
	          break;
	        }
	        nextFiber = nextFiber.return;
	      }
	    fiber = nextFiber;
	  }
	}
	function propagateParentContextChanges(
	  current,
	  workInProgress,
	  renderLanes,
	  forcePropagateEntireTree
	) {
	  current = null;
	  for (
	    var parent = workInProgress, isInsidePropagationBailout = false;
	    null !== parent;

	  ) {
	    if (!isInsidePropagationBailout)
	      if (0 !== (parent.flags & 524288)) isInsidePropagationBailout = true;
	      else if (0 !== (parent.flags & 262144)) break;
	    if (10 === parent.tag) {
	      var currentParent = parent.alternate;
	      if (null === currentParent) throw Error(formatProdErrorMessage(387));
	      currentParent = currentParent.memoizedProps;
	      if (null !== currentParent) {
	        var context = parent.type;
	        objectIs(parent.pendingProps.value, currentParent.value) ||
	          (null !== current ? current.push(context) : (current = [context]));
	      }
	    } else if (parent === hostTransitionProviderCursor.current) {
	      currentParent = parent.alternate;
	      if (null === currentParent) throw Error(formatProdErrorMessage(387));
	      currentParent.memoizedState.memoizedState !==
	        parent.memoizedState.memoizedState &&
	        (null !== current
	          ? current.push(HostTransitionContext)
	          : (current = [HostTransitionContext]));
	    }
	    parent = parent.return;
	  }
	  null !== current &&
	    propagateContextChanges(
	      workInProgress,
	      current,
	      renderLanes,
	      forcePropagateEntireTree
	    );
	  workInProgress.flags |= 262144;
	  return null !== current;
	}
	function checkIfContextChanged(currentDependencies) {
	  for (
	    currentDependencies = currentDependencies.firstContext;
	    null !== currentDependencies;

	  ) {
	    if (
	      !objectIs(
	        currentDependencies.context._currentValue,
	        currentDependencies.memoizedValue
	      )
	    )
	      return true;
	    currentDependencies = currentDependencies.next;
	  }
	  return false;
	}
	function prepareToReadContext(workInProgress) {
	  currentlyRenderingFiber$1 = workInProgress;
	  lastContextDependency = null;
	  workInProgress = workInProgress.dependencies;
	  null !== workInProgress && (workInProgress.firstContext = null);
	}
	function readContext(context) {
	  return readContextForConsumer(currentlyRenderingFiber$1, context);
	}
	function readContextDuringReconciliation(consumer, context) {
	  null === currentlyRenderingFiber$1 && prepareToReadContext(consumer);
	  return readContextForConsumer(consumer, context);
	}
	function readContextForConsumer(consumer, context) {
	  var value = context._currentValue;
	  context = { context: context, memoizedValue: value, next: null };
	  if (null === lastContextDependency) {
	    if (null === consumer) throw Error(formatProdErrorMessage(308));
	    lastContextDependency = context;
	    consumer.dependencies = { lanes: 0, firstContext: context };
	    consumer.flags |= 524288;
	  } else lastContextDependency = lastContextDependency.next = context;
	  return value;
	}
	var AbortControllerLocal =
	    "undefined" !== typeof AbortController
	      ? AbortController
	      : function () {
	          var listeners = [],
	            signal = (this.signal = {
	              aborted: false,
	              addEventListener: function (type, listener) {
	                listeners.push(listener);
	              }
	            });
	          this.abort = function () {
	            signal.aborted = true;
	            listeners.forEach(function (listener) {
	              return listener();
	            });
	          };
	        },
	  scheduleCallback$2 = Scheduler.unstable_scheduleCallback,
	  NormalPriority = Scheduler.unstable_NormalPriority,
	  CacheContext = {
	    $$typeof: REACT_CONTEXT_TYPE,
	    Consumer: null,
	    Provider: null,
	    _currentValue: null,
	    _currentValue2: null,
	    _threadCount: 0
	  };
	function createCache() {
	  return {
	    controller: new AbortControllerLocal(),
	    data: new Map(),
	    refCount: 0
	  };
	}
	function releaseCache(cache) {
	  cache.refCount--;
	  0 === cache.refCount &&
	    scheduleCallback$2(NormalPriority, function () {
	      cache.controller.abort();
	    });
	}
	function queueTransitionTypes(root, transitionTypes) {
	  if (0 !== (root.pendingLanes & 4194048)) {
	    var queued = root.transitionTypes;
	    null === queued && (queued = root.transitionTypes = []);
	    for (root = 0; root < transitionTypes.length; root++) {
	      var transitionType = transitionTypes[root];
	      -1 === queued.indexOf(transitionType) && queued.push(transitionType);
	    }
	  }
	}
	var entangledTransitionTypes = null;
	function claimQueuedTransitionTypes(root) {
	  var claimed = root.transitionTypes;
	  root.transitionTypes = null;
	  return claimed;
	}
	var currentEntangledListeners = null,
	  currentEntangledPendingCount = 0,
	  currentEntangledLane = 0,
	  currentEntangledActionThenable = null;
	function entangleAsyncAction(transition, thenable) {
	  if (null === currentEntangledListeners) {
	    var entangledListeners = (currentEntangledListeners = []);
	    currentEntangledPendingCount = 0;
	    currentEntangledLane = requestTransitionLane();
	    currentEntangledActionThenable = {
	      status: "pending",
	      value: void 0,
	      then: function (resolve) {
	        entangledListeners.push(resolve);
	      }
	    };
	  }
	  currentEntangledPendingCount++;
	  thenable.then(pingEngtangledActionScope, pingEngtangledActionScope);
	  return thenable;
	}
	function pingEngtangledActionScope() {
	  if (
	    0 === --currentEntangledPendingCount &&
	    ((entangledTransitionTypes = null), null !== currentEntangledListeners)
	  ) {
	    null !== currentEntangledActionThenable &&
	      (currentEntangledActionThenable.status = "fulfilled");
	    var listeners = currentEntangledListeners;
	    currentEntangledListeners = null;
	    currentEntangledLane = 0;
	    currentEntangledActionThenable = null;
	    for (var i = 0; i < listeners.length; i++) (0, listeners[i])();
	  }
	}
	function chainThenableValue(thenable, result) {
	  var listeners = [],
	    thenableWithOverride = {
	      status: "pending",
	      value: null,
	      reason: null,
	      then: function (resolve) {
	        listeners.push(resolve);
	      }
	    };
	  thenable.then(
	    function () {
	      thenableWithOverride.status = "fulfilled";
	      thenableWithOverride.value = result;
	      for (var i = 0; i < listeners.length; i++) (0, listeners[i])(result);
	    },
	    function (error) {
	      thenableWithOverride.status = "rejected";
	      thenableWithOverride.reason = error;
	      for (error = 0; error < listeners.length; error++)
	        (0, listeners[error])(void 0);
	    }
	  );
	  return thenableWithOverride;
	}
	var prevOnStartTransitionFinish = ReactSharedInternals.S;
	ReactSharedInternals.S = function (transition, returnValue) {
	  globalMostRecentTransitionTime = now();
	  "object" === typeof returnValue &&
	    null !== returnValue &&
	    "function" === typeof returnValue.then &&
	    entangleAsyncAction(transition, returnValue);
	  if (null !== entangledTransitionTypes)
	    for (var root$28 = firstScheduledRoot; null !== root$28; )
	      queueTransitionTypes(root$28, entangledTransitionTypes),
	        (root$28 = root$28.next);
	  root$28 = transition.types;
	  if (null !== root$28) {
	    for (var root$29 = firstScheduledRoot; null !== root$29; )
	      queueTransitionTypes(root$29, root$28), (root$29 = root$29.next);
	    if (0 !== currentEntangledLane) {
	      root$29 = entangledTransitionTypes;
	      null === root$29 && (root$29 = entangledTransitionTypes = []);
	      for (var i = 0; i < root$28.length; i++) {
	        var transitionType = root$28[i];
	        -1 === root$29.indexOf(transitionType) && root$29.push(transitionType);
	      }
	    }
	  }
	  null !== prevOnStartTransitionFinish &&
	    prevOnStartTransitionFinish(transition, returnValue);
	};
	var resumedCache = createCursor(null);
	function peekCacheFromPool() {
	  var cacheResumedFromPreviousRender = resumedCache.current;
	  return null !== cacheResumedFromPreviousRender
	    ? cacheResumedFromPreviousRender
	    : workInProgressRoot.pooledCache;
	}
	function pushTransition(offscreenWorkInProgress, prevCachePool) {
	  null === prevCachePool
	    ? push(resumedCache, resumedCache.current)
	    : push(resumedCache, prevCachePool.pool);
	}
	function getSuspendedCache() {
	  var cacheFromPool = peekCacheFromPool();
	  return null === cacheFromPool
	    ? null
	    : { parent: CacheContext._currentValue, pool: cacheFromPool };
	}
	var SuspenseException = Error(formatProdErrorMessage(460)),
	  SuspenseyCommitException = Error(formatProdErrorMessage(474)),
	  SuspenseActionException = Error(formatProdErrorMessage(542)),
	  noopSuspenseyCommitThenable = { then: function () {} };
	function isThenableResolved(thenable) {
	  thenable = thenable.status;
	  return "fulfilled" === thenable || "rejected" === thenable;
	}
	function trackUsedThenable(thenableState, thenable, index) {
	  index = thenableState[index];
	  void 0 === index
	    ? thenableState.push(thenable)
	    : index !== thenable && (thenable.then(noop$1, noop$1), (thenable = index));
	  switch (thenable.status) {
	    case "fulfilled":
	      return thenable.value;
	    case "rejected":
	      thenableState = thenable.reason;
	      checkIfUseWrappedInAsyncCatch(thenableState);
	      if (void 0 === thenableState && !("reason" in thenable))
	        throw Error(formatProdErrorMessage(600));
	      throw thenableState;
	    default:
	      if ("string" === typeof thenable.status) thenable.then(noop$1, noop$1);
	      else {
	        thenableState = workInProgressRoot;
	        if (null !== thenableState && 100 < thenableState.shellSuspendCounter)
	          throw Error(formatProdErrorMessage(482));
	        thenableState = thenable;
	        thenableState.status = "pending";
	        thenableState.then(
	          function (fulfilledValue) {
	            if ("pending" === thenable.status) {
	              var fulfilledThenable = thenable;
	              fulfilledThenable.status = "fulfilled";
	              fulfilledThenable.value = fulfilledValue;
	            }
	          },
	          function (error) {
	            if ("pending" === thenable.status) {
	              var rejectedThenable = thenable;
	              rejectedThenable.status = "rejected";
	              rejectedThenable.reason = error;
	            }
	          }
	        );
	      }
	      switch (thenable.status) {
	        case "fulfilled":
	          return thenable.value;
	        case "rejected":
	          throw (
	            ((thenableState = thenable.reason),
	            checkIfUseWrappedInAsyncCatch(thenableState),
	            thenableState)
	          );
	      }
	      suspendedThenable = thenable;
	      throw SuspenseException;
	  }
	}
	function resolveLazy(lazyType) {
	  try {
	    var init = lazyType._init;
	    return init(lazyType._payload);
	  } catch (x) {
	    if (null !== x && "object" === typeof x && "function" === typeof x.then)
	      throw ((suspendedThenable = x), SuspenseException);
	    throw x;
	  }
	}
	var suspendedThenable = null;
	function getSuspendedThenable() {
	  if (null === suspendedThenable) throw Error(formatProdErrorMessage(459));
	  var thenable = suspendedThenable;
	  suspendedThenable = null;
	  return thenable;
	}
	function checkIfUseWrappedInAsyncCatch(rejectedReason) {
	  if (
	    rejectedReason === SuspenseException ||
	    rejectedReason === SuspenseActionException
	  )
	    throw Error(formatProdErrorMessage(483));
	}
	var thenableState$1 = null,
	  thenableIndexCounter$1 = 0;
	function unwrapThenable(thenable) {
	  var index = thenableIndexCounter$1;
	  thenableIndexCounter$1 += 1;
	  null === thenableState$1 && (thenableState$1 = []);
	  return trackUsedThenable(thenableState$1, thenable, index);
	}
	function coerceRef(workInProgress, element) {
	  element = element.props.ref;
	  workInProgress.ref = void 0 !== element ? element : null;
	}
	function throwOnInvalidObjectTypeImpl(returnFiber, newChild) {
	  if (newChild.$$typeof === REACT_LEGACY_ELEMENT_TYPE)
	    throw Error(formatProdErrorMessage(525));
	  returnFiber = Object.prototype.toString.call(newChild);
	  throw Error(
	    formatProdErrorMessage(
	      31,
	      "[object Object]" === returnFiber
	        ? "object with keys {" + Object.keys(newChild).join(", ") + "}"
	        : returnFiber
	    )
	  );
	}
	function createChildReconciler(shouldTrackSideEffects) {
	  function deleteChild(returnFiber, childToDelete) {
	    if (shouldTrackSideEffects) {
	      var deletions = returnFiber.deletions;
	      null === deletions
	        ? ((returnFiber.deletions = [childToDelete]), (returnFiber.flags |= 16))
	        : deletions.push(childToDelete);
	    }
	  }
	  function deleteRemainingChildren(returnFiber, currentFirstChild) {
	    if (!shouldTrackSideEffects) return null;
	    for (; null !== currentFirstChild; )
	      deleteChild(returnFiber, currentFirstChild),
	        (currentFirstChild = currentFirstChild.sibling);
	    return null;
	  }
	  function mapRemainingChildren(currentFirstChild) {
	    for (var existingChildren = new Map(); null !== currentFirstChild; )
	      null === currentFirstChild.key
	        ? existingChildren.set(currentFirstChild.index, currentFirstChild)
	        : existingChildren.set(currentFirstChild.key, currentFirstChild),
	        (currentFirstChild = currentFirstChild.sibling);
	    return existingChildren;
	  }
	  function useFiber(fiber, pendingProps) {
	    fiber = createWorkInProgress(fiber, pendingProps);
	    fiber.index = 0;
	    fiber.sibling = null;
	    return fiber;
	  }
	  function placeChild(newFiber, lastPlacedIndex, newIndex) {
	    newFiber.index = newIndex;
	    if (!shouldTrackSideEffects)
	      return (newFiber.flags |= 1048576), lastPlacedIndex;
	    newIndex = newFiber.alternate;
	    if (null !== newIndex)
	      return (
	        (newIndex = newIndex.index),
	        newIndex < lastPlacedIndex
	          ? ((newFiber.flags |= 2), lastPlacedIndex)
	          : newIndex
	      );
	    newFiber.flags |= 134217730;
	    return lastPlacedIndex;
	  }
	  function placeSingleChild(newFiber) {
	    shouldTrackSideEffects &&
	      null === newFiber.alternate &&
	      (newFiber.flags |= 134217730);
	    return newFiber;
	  }
	  function updateTextNode(returnFiber, current, textContent, lanes) {
	    if (null === current || 6 !== current.tag)
	      return (
	        (current = createFiberFromText(textContent, returnFiber.mode, lanes)),
	        (current.return = returnFiber),
	        current
	      );
	    current = useFiber(current, textContent);
	    current.return = returnFiber;
	    return current;
	  }
	  function updateElement(returnFiber, current, element, lanes) {
	    var elementType = element.type;
	    if (elementType === REACT_FRAGMENT_TYPE)
	      return (
	        (returnFiber = updateFragment(
	          returnFiber,
	          current,
	          element.props.children,
	          lanes,
	          element.key
	        )),
	        coerceRef(returnFiber, element),
	        returnFiber
	      );
	    if (
	      null !== current &&
	      (current.elementType === elementType ||
	        ("object" === typeof elementType &&
	          null !== elementType &&
	          elementType.$$typeof === REACT_LAZY_TYPE &&
	          resolveLazy(elementType) === current.type))
	    )
	      return (
	        (current = useFiber(current, element.props)),
	        coerceRef(current, element),
	        (current.return = returnFiber),
	        current
	      );
	    current = createFiberFromTypeAndProps(
	      element.type,
	      element.key,
	      element.props,
	      null,
	      returnFiber.mode,
	      lanes
	    );
	    coerceRef(current, element);
	    current.return = returnFiber;
	    return current;
	  }
	  function updatePortal(returnFiber, current, portal, lanes) {
	    if (
	      null === current ||
	      4 !== current.tag ||
	      current.stateNode.containerInfo !== portal.containerInfo ||
	      current.stateNode.implementation !== portal.implementation
	    )
	      return (
	        (current = createFiberFromPortal(portal, returnFiber.mode, lanes)),
	        (current.return = returnFiber),
	        current
	      );
	    current = useFiber(current, portal.children || []);
	    current.return = returnFiber;
	    return current;
	  }
	  function updateFragment(returnFiber, current, fragment, lanes, key) {
	    if (null === current || 7 !== current.tag)
	      return (
	        (current = createFiberFromFragment(
	          fragment,
	          returnFiber.mode,
	          lanes,
	          key
	        )),
	        (current.return = returnFiber),
	        current
	      );
	    current = useFiber(current, fragment);
	    current.return = returnFiber;
	    return current;
	  }
	  function createChild(returnFiber, newChild, lanes) {
	    if (
	      ("string" === typeof newChild && "" !== newChild) ||
	      "number" === typeof newChild ||
	      "bigint" === typeof newChild
	    )
	      return (
	        (newChild = createFiberFromText(
	          "" + newChild,
	          returnFiber.mode,
	          lanes
	        )),
	        (newChild.return = returnFiber),
	        newChild
	      );
	    if ("object" === typeof newChild && null !== newChild) {
	      switch (newChild.$$typeof) {
	        case REACT_ELEMENT_TYPE:
	          return (
	            (lanes = createFiberFromTypeAndProps(
	              newChild.type,
	              newChild.key,
	              newChild.props,
	              null,
	              returnFiber.mode,
	              lanes
	            )),
	            coerceRef(lanes, newChild),
	            (lanes.return = returnFiber),
	            lanes
	          );
	        case REACT_PORTAL_TYPE:
	          return (
	            (newChild = createFiberFromPortal(
	              newChild,
	              returnFiber.mode,
	              lanes
	            )),
	            (newChild.return = returnFiber),
	            newChild
	          );
	        case REACT_LAZY_TYPE:
	          return (
	            (newChild = resolveLazy(newChild)),
	            createChild(returnFiber, newChild, lanes)
	          );
	      }
	      if (isArrayImpl(newChild) || getIteratorFn(newChild))
	        return (
	          (newChild = createFiberFromFragment(
	            newChild,
	            returnFiber.mode,
	            lanes,
	            null
	          )),
	          (newChild.return = returnFiber),
	          newChild
	        );
	      if ("function" === typeof newChild.then)
	        return createChild(returnFiber, unwrapThenable(newChild), lanes);
	      if (newChild.$$typeof === REACT_CONTEXT_TYPE)
	        return createChild(
	          returnFiber,
	          readContextDuringReconciliation(returnFiber, newChild),
	          lanes
	        );
	      throwOnInvalidObjectTypeImpl(returnFiber, newChild);
	    }
	    return null;
	  }
	  function updateSlot(returnFiber, oldFiber, newChild, lanes) {
	    var key = null !== oldFiber ? oldFiber.key : null;
	    if (
	      ("string" === typeof newChild && "" !== newChild) ||
	      "number" === typeof newChild ||
	      "bigint" === typeof newChild
	    )
	      return null !== key
	        ? null
	        : updateTextNode(returnFiber, oldFiber, "" + newChild, lanes);
	    if ("object" === typeof newChild && null !== newChild) {
	      switch (newChild.$$typeof) {
	        case REACT_ELEMENT_TYPE:
	          return newChild.key === key
	            ? updateElement(returnFiber, oldFiber, newChild, lanes)
	            : null;
	        case REACT_PORTAL_TYPE:
	          return newChild.key === key
	            ? updatePortal(returnFiber, oldFiber, newChild, lanes)
	            : null;
	        case REACT_LAZY_TYPE:
	          return (
	            (newChild = resolveLazy(newChild)),
	            updateSlot(returnFiber, oldFiber, newChild, lanes)
	          );
	      }
	      if (isArrayImpl(newChild) || getIteratorFn(newChild))
	        return null !== key
	          ? null
	          : updateFragment(returnFiber, oldFiber, newChild, lanes, null);
	      if ("function" === typeof newChild.then)
	        return updateSlot(
	          returnFiber,
	          oldFiber,
	          unwrapThenable(newChild),
	          lanes
	        );
	      if (newChild.$$typeof === REACT_CONTEXT_TYPE)
	        return updateSlot(
	          returnFiber,
	          oldFiber,
	          readContextDuringReconciliation(returnFiber, newChild),
	          lanes
	        );
	      throwOnInvalidObjectTypeImpl(returnFiber, newChild);
	    }
	    return null;
	  }
	  function updateFromMap(
	    existingChildren,
	    returnFiber,
	    newIdx,
	    newChild,
	    lanes
	  ) {
	    if (
	      ("string" === typeof newChild && "" !== newChild) ||
	      "number" === typeof newChild ||
	      "bigint" === typeof newChild
	    )
	      return (
	        (existingChildren = existingChildren.get(newIdx) || null),
	        updateTextNode(returnFiber, existingChildren, "" + newChild, lanes)
	      );
	    if ("object" === typeof newChild && null !== newChild) {
	      switch (newChild.$$typeof) {
	        case REACT_ELEMENT_TYPE:
	          return (
	            (existingChildren =
	              existingChildren.get(
	                null === newChild.key ? newIdx : newChild.key
	              ) || null),
	            updateElement(returnFiber, existingChildren, newChild, lanes)
	          );
	        case REACT_PORTAL_TYPE:
	          return (
	            (existingChildren =
	              existingChildren.get(
	                null === newChild.key ? newIdx : newChild.key
	              ) || null),
	            updatePortal(returnFiber, existingChildren, newChild, lanes)
	          );
	        case REACT_LAZY_TYPE:
	          return (
	            (newChild = resolveLazy(newChild)),
	            updateFromMap(
	              existingChildren,
	              returnFiber,
	              newIdx,
	              newChild,
	              lanes
	            )
	          );
	      }
	      if (isArrayImpl(newChild) || getIteratorFn(newChild))
	        return (
	          (existingChildren = existingChildren.get(newIdx) || null),
	          updateFragment(returnFiber, existingChildren, newChild, lanes, null)
	        );
	      if ("function" === typeof newChild.then)
	        return updateFromMap(
	          existingChildren,
	          returnFiber,
	          newIdx,
	          unwrapThenable(newChild),
	          lanes
	        );
	      if (newChild.$$typeof === REACT_CONTEXT_TYPE)
	        return updateFromMap(
	          existingChildren,
	          returnFiber,
	          newIdx,
	          readContextDuringReconciliation(returnFiber, newChild),
	          lanes
	        );
	      throwOnInvalidObjectTypeImpl(returnFiber, newChild);
	    }
	    return null;
	  }
	  function reconcileChildrenArray(
	    returnFiber,
	    currentFirstChild,
	    newChildren,
	    lanes
	  ) {
	    for (
	      var resultingFirstChild = null,
	        previousNewFiber = null,
	        oldFiber = currentFirstChild,
	        newIdx = (currentFirstChild = 0),
	        nextOldFiber = null;
	      null !== oldFiber && newIdx < newChildren.length;
	      newIdx++
	    ) {
	      oldFiber.index > newIdx
	        ? ((nextOldFiber = oldFiber), (oldFiber = null))
	        : (nextOldFiber = oldFiber.sibling);
	      var newFiber = updateSlot(
	        returnFiber,
	        oldFiber,
	        newChildren[newIdx],
	        lanes
	      );
	      if (null === newFiber) {
	        null === oldFiber && (oldFiber = nextOldFiber);
	        break;
	      }
	      shouldTrackSideEffects &&
	        oldFiber &&
	        null === newFiber.alternate &&
	        deleteChild(returnFiber, oldFiber);
	      currentFirstChild = placeChild(newFiber, currentFirstChild, newIdx);
	      null === previousNewFiber
	        ? (resultingFirstChild = newFiber)
	        : (previousNewFiber.sibling = newFiber);
	      previousNewFiber = newFiber;
	      oldFiber = nextOldFiber;
	    }
	    if (newIdx === newChildren.length)
	      return (
	        deleteRemainingChildren(returnFiber, oldFiber),
	        isHydrating && pushTreeFork(returnFiber, newIdx),
	        resultingFirstChild
	      );
	    if (null === oldFiber) {
	      for (; newIdx < newChildren.length; newIdx++)
	        (oldFiber = createChild(returnFiber, newChildren[newIdx], lanes)),
	          null !== oldFiber &&
	            ((currentFirstChild = placeChild(
	              oldFiber,
	              currentFirstChild,
	              newIdx
	            )),
	            null === previousNewFiber
	              ? (resultingFirstChild = oldFiber)
	              : (previousNewFiber.sibling = oldFiber),
	            (previousNewFiber = oldFiber));
	      isHydrating && pushTreeFork(returnFiber, newIdx);
	      return resultingFirstChild;
	    }
	    for (
	      oldFiber = mapRemainingChildren(oldFiber);
	      newIdx < newChildren.length;
	      newIdx++
	    )
	      (nextOldFiber = updateFromMap(
	        oldFiber,
	        returnFiber,
	        newIdx,
	        newChildren[newIdx],
	        lanes
	      )),
	        null !== nextOldFiber &&
	          (shouldTrackSideEffects &&
	            ((newFiber = nextOldFiber.alternate),
	            null !== newFiber &&
	              oldFiber.delete(null === newFiber.key ? newIdx : newFiber.key)),
	          (currentFirstChild = placeChild(
	            nextOldFiber,
	            currentFirstChild,
	            newIdx
	          )),
	          null === previousNewFiber
	            ? (resultingFirstChild = nextOldFiber)
	            : (previousNewFiber.sibling = nextOldFiber),
	          (previousNewFiber = nextOldFiber));
	    shouldTrackSideEffects &&
	      oldFiber.forEach(function (child) {
	        return deleteChild(returnFiber, child);
	      });
	    isHydrating && pushTreeFork(returnFiber, newIdx);
	    return resultingFirstChild;
	  }
	  function reconcileChildrenIterator(
	    returnFiber,
	    currentFirstChild,
	    newChildren,
	    lanes
	  ) {
	    if (null == newChildren) throw Error(formatProdErrorMessage(151));
	    for (
	      var resultingFirstChild = null,
	        previousNewFiber = null,
	        oldFiber = currentFirstChild,
	        newIdx = (currentFirstChild = 0),
	        nextOldFiber = null,
	        step = newChildren.next();
	      null !== oldFiber && !step.done;
	      newIdx++, step = newChildren.next()
	    ) {
	      oldFiber.index > newIdx
	        ? ((nextOldFiber = oldFiber), (oldFiber = null))
	        : (nextOldFiber = oldFiber.sibling);
	      var newFiber = updateSlot(returnFiber, oldFiber, step.value, lanes);
	      if (null === newFiber) {
	        null === oldFiber && (oldFiber = nextOldFiber);
	        break;
	      }
	      shouldTrackSideEffects &&
	        oldFiber &&
	        null === newFiber.alternate &&
	        deleteChild(returnFiber, oldFiber);
	      currentFirstChild = placeChild(newFiber, currentFirstChild, newIdx);
	      null === previousNewFiber
	        ? (resultingFirstChild = newFiber)
	        : (previousNewFiber.sibling = newFiber);
	      previousNewFiber = newFiber;
	      oldFiber = nextOldFiber;
	    }
	    if (step.done)
	      return (
	        deleteRemainingChildren(returnFiber, oldFiber),
	        isHydrating && pushTreeFork(returnFiber, newIdx),
	        resultingFirstChild
	      );
	    if (null === oldFiber) {
	      for (; !step.done; newIdx++, step = newChildren.next())
	        (step = createChild(returnFiber, step.value, lanes)),
	          null !== step &&
	            ((currentFirstChild = placeChild(step, currentFirstChild, newIdx)),
	            null === previousNewFiber
	              ? (resultingFirstChild = step)
	              : (previousNewFiber.sibling = step),
	            (previousNewFiber = step));
	      isHydrating && pushTreeFork(returnFiber, newIdx);
	      return resultingFirstChild;
	    }
	    for (
	      oldFiber = mapRemainingChildren(oldFiber);
	      !step.done;
	      newIdx++, step = newChildren.next()
	    )
	      (step = updateFromMap(oldFiber, returnFiber, newIdx, step.value, lanes)),
	        null !== step &&
	          (shouldTrackSideEffects &&
	            ((nextOldFiber = step.alternate),
	            null !== nextOldFiber &&
	              oldFiber.delete(
	                null === nextOldFiber.key ? newIdx : nextOldFiber.key
	              )),
	          (currentFirstChild = placeChild(step, currentFirstChild, newIdx)),
	          null === previousNewFiber
	            ? (resultingFirstChild = step)
	            : (previousNewFiber.sibling = step),
	          (previousNewFiber = step));
	    shouldTrackSideEffects &&
	      oldFiber.forEach(function (child) {
	        return deleteChild(returnFiber, child);
	      });
	    isHydrating && pushTreeFork(returnFiber, newIdx);
	    return resultingFirstChild;
	  }
	  function reconcileChildFibersImpl(
	    returnFiber,
	    currentFirstChild,
	    newChild,
	    lanes
	  ) {
	    "object" === typeof newChild &&
	      null !== newChild &&
	      newChild.type === REACT_FRAGMENT_TYPE &&
	      null === newChild.key &&
	      void 0 === newChild.props.ref &&
	      (newChild = newChild.props.children);
	    if ("object" === typeof newChild && null !== newChild) {
	      switch (newChild.$$typeof) {
	        case REACT_ELEMENT_TYPE:
	          a: {
	            for (var key = newChild.key; null !== currentFirstChild; ) {
	              if (currentFirstChild.key === key) {
	                key = newChild.type;
	                if (key === REACT_FRAGMENT_TYPE) {
	                  if (7 === currentFirstChild.tag) {
	                    deleteRemainingChildren(
	                      returnFiber,
	                      currentFirstChild.sibling
	                    );
	                    lanes = useFiber(
	                      currentFirstChild,
	                      newChild.props.children
	                    );
	                    coerceRef(lanes, newChild);
	                    lanes.return = returnFiber;
	                    returnFiber = lanes;
	                    break a;
	                  }
	                } else if (
	                  currentFirstChild.elementType === key ||
	                  ("object" === typeof key &&
	                    null !== key &&
	                    key.$$typeof === REACT_LAZY_TYPE &&
	                    resolveLazy(key) === currentFirstChild.type)
	                ) {
	                  deleteRemainingChildren(
	                    returnFiber,
	                    currentFirstChild.sibling
	                  );
	                  lanes = useFiber(currentFirstChild, newChild.props);
	                  coerceRef(lanes, newChild);
	                  lanes.return = returnFiber;
	                  returnFiber = lanes;
	                  break a;
	                }
	                deleteRemainingChildren(returnFiber, currentFirstChild);
	                break;
	              } else deleteChild(returnFiber, currentFirstChild);
	              currentFirstChild = currentFirstChild.sibling;
	            }
	            newChild.type === REACT_FRAGMENT_TYPE
	              ? ((lanes = createFiberFromFragment(
	                  newChild.props.children,
	                  returnFiber.mode,
	                  lanes,
	                  newChild.key
	                )),
	                coerceRef(lanes, newChild),
	                (lanes.return = returnFiber),
	                (returnFiber = lanes))
	              : ((lanes = createFiberFromTypeAndProps(
	                  newChild.type,
	                  newChild.key,
	                  newChild.props,
	                  null,
	                  returnFiber.mode,
	                  lanes
	                )),
	                coerceRef(lanes, newChild),
	                (lanes.return = returnFiber),
	                (returnFiber = lanes));
	          }
	          return placeSingleChild(returnFiber);
	        case REACT_PORTAL_TYPE:
	          a: {
	            for (key = newChild.key; null !== currentFirstChild; ) {
	              if (currentFirstChild.key === key)
	                if (
	                  4 === currentFirstChild.tag &&
	                  currentFirstChild.stateNode.containerInfo ===
	                    newChild.containerInfo &&
	                  currentFirstChild.stateNode.implementation ===
	                    newChild.implementation
	                ) {
	                  deleteRemainingChildren(
	                    returnFiber,
	                    currentFirstChild.sibling
	                  );
	                  lanes = useFiber(currentFirstChild, newChild.children || []);
	                  lanes.return = returnFiber;
	                  returnFiber = lanes;
	                  break a;
	                } else {
	                  deleteRemainingChildren(returnFiber, currentFirstChild);
	                  break;
	                }
	              else deleteChild(returnFiber, currentFirstChild);
	              currentFirstChild = currentFirstChild.sibling;
	            }
	            lanes = createFiberFromPortal(newChild, returnFiber.mode, lanes);
	            lanes.return = returnFiber;
	            returnFiber = lanes;
	          }
	          return placeSingleChild(returnFiber);
	        case REACT_LAZY_TYPE:
	          return (
	            (newChild = resolveLazy(newChild)),
	            reconcileChildFibersImpl(
	              returnFiber,
	              currentFirstChild,
	              newChild,
	              lanes
	            )
	          );
	      }
	      if (isArrayImpl(newChild))
	        return reconcileChildrenArray(
	          returnFiber,
	          currentFirstChild,
	          newChild,
	          lanes
	        );
	      if (getIteratorFn(newChild)) {
	        key = getIteratorFn(newChild);
	        if ("function" !== typeof key) throw Error(formatProdErrorMessage(150));
	        newChild = key.call(newChild);
	        return reconcileChildrenIterator(
	          returnFiber,
	          currentFirstChild,
	          newChild,
	          lanes
	        );
	      }
	      if ("function" === typeof newChild.then)
	        return reconcileChildFibersImpl(
	          returnFiber,
	          currentFirstChild,
	          unwrapThenable(newChild),
	          lanes
	        );
	      if (newChild.$$typeof === REACT_CONTEXT_TYPE)
	        return reconcileChildFibersImpl(
	          returnFiber,
	          currentFirstChild,
	          readContextDuringReconciliation(returnFiber, newChild),
	          lanes
	        );
	      throwOnInvalidObjectTypeImpl(returnFiber, newChild);
	    }
	    return ("string" === typeof newChild && "" !== newChild) ||
	      "number" === typeof newChild ||
	      "bigint" === typeof newChild
	      ? ((newChild = "" + newChild),
	        null !== currentFirstChild && 6 === currentFirstChild.tag
	          ? (deleteRemainingChildren(returnFiber, currentFirstChild.sibling),
	            (lanes = useFiber(currentFirstChild, newChild)),
	            (lanes.return = returnFiber),
	            (returnFiber = lanes))
	          : (deleteRemainingChildren(returnFiber, currentFirstChild),
	            (lanes = createFiberFromText(newChild, returnFiber.mode, lanes)),
	            (lanes.return = returnFiber),
	            (returnFiber = lanes)),
	        placeSingleChild(returnFiber))
	      : deleteRemainingChildren(returnFiber, currentFirstChild);
	  }
	  return function (returnFiber, currentFirstChild, newChild, lanes) {
	    try {
	      thenableIndexCounter$1 = 0;
	      var firstChildFiber = reconcileChildFibersImpl(
	        returnFiber,
	        currentFirstChild,
	        newChild,
	        lanes
	      );
	      thenableState$1 = null;
	      return firstChildFiber;
	    } catch (x) {
	      if (x === SuspenseException || x === SuspenseActionException) throw x;
	      var fiber = createFiberImplClass(29, x, null, returnFiber.mode);
	      fiber.lanes = lanes;
	      fiber.return = returnFiber;
	      return fiber;
	    } finally {
	    }
	  };
	}
	var reconcileChildFibers = createChildReconciler(true),
	  mountChildFibers = createChildReconciler(false),
	  hasForceUpdate = false;
	function initializeUpdateQueue(fiber) {
	  fiber.updateQueue = {
	    baseState: fiber.memoizedState,
	    firstBaseUpdate: null,
	    lastBaseUpdate: null,
	    shared: { pending: null, lanes: 0, hiddenCallbacks: null },
	    callbacks: null
	  };
	}
	function cloneUpdateQueue(current, workInProgress) {
	  current = current.updateQueue;
	  workInProgress.updateQueue === current &&
	    (workInProgress.updateQueue = {
	      baseState: current.baseState,
	      firstBaseUpdate: current.firstBaseUpdate,
	      lastBaseUpdate: current.lastBaseUpdate,
	      shared: current.shared,
	      callbacks: null
	    });
	}
	function createUpdate(lane) {
	  return { lane: lane, tag: 0, payload: null, callback: null, next: null };
	}
	function enqueueUpdate(fiber, update, lane) {
	  var updateQueue = fiber.updateQueue;
	  if (null === updateQueue) return null;
	  updateQueue = updateQueue.shared;
	  if (0 !== (executionContext & 2)) {
	    var pending = updateQueue.pending;
	    null === pending
	      ? (update.next = update)
	      : ((update.next = pending.next), (pending.next = update));
	    updateQueue.pending = update;
	    update = getRootForUpdatedFiber(fiber);
	    markUpdateLaneFromFiberToRoot(fiber, null, lane);
	    return update;
	  }
	  enqueueUpdate$1(fiber, updateQueue, update, lane);
	  return getRootForUpdatedFiber(fiber);
	}
	function entangleTransitions(root, fiber, lane) {
	  fiber = fiber.updateQueue;
	  if (null !== fiber && ((fiber = fiber.shared), 0 !== (lane & 4194048))) {
	    var queueLanes = fiber.lanes;
	    queueLanes &= root.pendingLanes;
	    lane |= queueLanes;
	    fiber.lanes = lane;
	    markRootEntangled(root, lane);
	  }
	}
	function enqueueCapturedUpdate(workInProgress, capturedUpdate) {
	  var queue = workInProgress.updateQueue,
	    current = workInProgress.alternate;
	  if (
	    null !== current &&
	    ((current = current.updateQueue), queue === current)
	  ) {
	    var newFirst = null,
	      newLast = null;
	    queue = queue.firstBaseUpdate;
	    if (null !== queue) {
	      do {
	        var clone = {
	          lane: queue.lane,
	          tag: queue.tag,
	          payload: queue.payload,
	          callback: null,
	          next: null
	        };
	        null === newLast
	          ? (newFirst = newLast = clone)
	          : (newLast = newLast.next = clone);
	        queue = queue.next;
	      } while (null !== queue);
	      null === newLast
	        ? (newFirst = newLast = capturedUpdate)
	        : (newLast = newLast.next = capturedUpdate);
	    } else newFirst = newLast = capturedUpdate;
	    queue = {
	      baseState: current.baseState,
	      firstBaseUpdate: newFirst,
	      lastBaseUpdate: newLast,
	      shared: current.shared,
	      callbacks: current.callbacks
	    };
	    workInProgress.updateQueue = queue;
	    return;
	  }
	  workInProgress = queue.lastBaseUpdate;
	  null === workInProgress
	    ? (queue.firstBaseUpdate = capturedUpdate)
	    : (workInProgress.next = capturedUpdate);
	  queue.lastBaseUpdate = capturedUpdate;
	}
	var didReadFromEntangledAsyncAction = false;
	function suspendIfUpdateReadFromEntangledAsyncAction() {
	  if (didReadFromEntangledAsyncAction) {
	    var entangledActionThenable = currentEntangledActionThenable;
	    if (null !== entangledActionThenable) throw entangledActionThenable;
	  }
	}
	function processUpdateQueue(
	  workInProgress$jscomp$0,
	  props,
	  instance$jscomp$0,
	  renderLanes
	) {
	  didReadFromEntangledAsyncAction = false;
	  var queue = workInProgress$jscomp$0.updateQueue;
	  hasForceUpdate = false;
	  var firstBaseUpdate = queue.firstBaseUpdate,
	    lastBaseUpdate = queue.lastBaseUpdate,
	    pendingQueue = queue.shared.pending;
	  if (null !== pendingQueue) {
	    queue.shared.pending = null;
	    var lastPendingUpdate = pendingQueue,
	      firstPendingUpdate = lastPendingUpdate.next;
	    lastPendingUpdate.next = null;
	    null === lastBaseUpdate
	      ? (firstBaseUpdate = firstPendingUpdate)
	      : (lastBaseUpdate.next = firstPendingUpdate);
	    lastBaseUpdate = lastPendingUpdate;
	    var current = workInProgress$jscomp$0.alternate;
	    null !== current &&
	      ((current = current.updateQueue),
	      (pendingQueue = current.lastBaseUpdate),
	      pendingQueue !== lastBaseUpdate &&
	        (null === pendingQueue
	          ? (current.firstBaseUpdate = firstPendingUpdate)
	          : (pendingQueue.next = firstPendingUpdate),
	        (current.lastBaseUpdate = lastPendingUpdate)));
	  }
	  if (null !== firstBaseUpdate) {
	    var newState = queue.baseState;
	    lastBaseUpdate = 0;
	    current = firstPendingUpdate = lastPendingUpdate = null;
	    pendingQueue = firstBaseUpdate;
	    do {
	      var updateLane = pendingQueue.lane & -536870913,
	        isHiddenUpdate = updateLane !== pendingQueue.lane;
	      if (
	        isHiddenUpdate
	          ? (workInProgressRootRenderLanes & updateLane) === updateLane
	          : (renderLanes & updateLane) === updateLane
	      ) {
	        0 !== updateLane &&
	          updateLane === currentEntangledLane &&
	          (didReadFromEntangledAsyncAction = true);
	        null !== current &&
	          (current = current.next =
	            {
	              lane: 0,
	              tag: pendingQueue.tag,
	              payload: pendingQueue.payload,
	              callback: null,
	              next: null
	            });
	        a: {
	          var workInProgress = workInProgress$jscomp$0,
	            update = pendingQueue;
	          updateLane = props;
	          var instance = instance$jscomp$0;
	          switch (update.tag) {
	            case 1:
	              workInProgress = update.payload;
	              if ("function" === typeof workInProgress) {
	                newState = workInProgress.call(instance, newState, updateLane);
	                break a;
	              }
	              newState = workInProgress;
	              break a;
	            case 3:
	              workInProgress.flags = (workInProgress.flags & -65537) | 128;
	            case 0:
	              workInProgress = update.payload;
	              updateLane =
	                "function" === typeof workInProgress
	                  ? workInProgress.call(instance, newState, updateLane)
	                  : workInProgress;
	              if (null === updateLane || void 0 === updateLane) break a;
	              newState = assign({}, newState, updateLane);
	              break a;
	            case 2:
	              hasForceUpdate = true;
	          }
	        }
	        updateLane = pendingQueue.callback;
	        null !== updateLane &&
	          ((workInProgress$jscomp$0.flags |= 64),
	          isHiddenUpdate && (workInProgress$jscomp$0.flags |= 8192),
	          (isHiddenUpdate = queue.callbacks),
	          null === isHiddenUpdate
	            ? (queue.callbacks = [updateLane])
	            : isHiddenUpdate.push(updateLane));
	      } else
	        (isHiddenUpdate = {
	          lane: updateLane,
	          tag: pendingQueue.tag,
	          payload: pendingQueue.payload,
	          callback: pendingQueue.callback,
	          next: null
	        }),
	          null === current
	            ? ((firstPendingUpdate = current = isHiddenUpdate),
	              (lastPendingUpdate = newState))
	            : (current = current.next = isHiddenUpdate),
	          (lastBaseUpdate |= updateLane);
	      pendingQueue = pendingQueue.next;
	      if (null === pendingQueue)
	        if (((pendingQueue = queue.shared.pending), null === pendingQueue))
	          break;
	        else
	          (isHiddenUpdate = pendingQueue),
	            (pendingQueue = isHiddenUpdate.next),
	            (isHiddenUpdate.next = null),
	            (queue.lastBaseUpdate = isHiddenUpdate),
	            (queue.shared.pending = null);
	    } while (1);
	    null === current && (lastPendingUpdate = newState);
	    queue.baseState = lastPendingUpdate;
	    queue.firstBaseUpdate = firstPendingUpdate;
	    queue.lastBaseUpdate = current;
	    null === firstBaseUpdate && (queue.shared.lanes = 0);
	    workInProgressRootSkippedLanes |= lastBaseUpdate;
	    workInProgress$jscomp$0.lanes = lastBaseUpdate;
	    workInProgress$jscomp$0.memoizedState = newState;
	  }
	}
	function callCallback(callback, context) {
	  if ("function" !== typeof callback)
	    throw Error(formatProdErrorMessage(191, callback));
	  callback.call(context);
	}
	function commitCallbacks(updateQueue, context) {
	  var callbacks = updateQueue.callbacks;
	  if (null !== callbacks)
	    for (
	      updateQueue.callbacks = null, updateQueue = 0;
	      updateQueue < callbacks.length;
	      updateQueue++
	    )
	      callCallback(callbacks[updateQueue], context);
	}
	var currentTreeHiddenStackCursor = createCursor(null),
	  prevEntangledRenderLanesCursor = createCursor(0);
	function pushHiddenContext(fiber, context) {
	  fiber = entangledRenderLanes;
	  push(prevEntangledRenderLanesCursor, fiber);
	  push(currentTreeHiddenStackCursor, context);
	  entangledRenderLanes = fiber | context.baseLanes;
	}
	function reuseHiddenContextOnStack() {
	  push(prevEntangledRenderLanesCursor, entangledRenderLanes);
	  push(currentTreeHiddenStackCursor, currentTreeHiddenStackCursor.current);
	}
	function popHiddenContext() {
	  entangledRenderLanes = prevEntangledRenderLanesCursor.current;
	  pop(currentTreeHiddenStackCursor);
	  pop(prevEntangledRenderLanesCursor);
	}
	var suspenseHandlerStackCursor = createCursor(null),
	  shellBoundary = null;
	function pushPrimaryTreeSuspenseHandler(handler) {
	  var current = handler.alternate;
	  push(suspenseStackCursor, suspenseStackCursor.current & 1);
	  push(suspenseHandlerStackCursor, handler);
	  null === shellBoundary &&
	    (null === current || null !== currentTreeHiddenStackCursor.current
	      ? (shellBoundary = handler)
	      : null !== current.memoizedState && (shellBoundary = handler));
	}
	function pushDehydratedActivitySuspenseHandler(fiber) {
	  push(suspenseStackCursor, suspenseStackCursor.current);
	  push(suspenseHandlerStackCursor, fiber);
	  null === shellBoundary && (shellBoundary = fiber);
	}
	function pushOffscreenSuspenseHandler(fiber) {
	  22 === fiber.tag
	    ? (push(suspenseStackCursor, suspenseStackCursor.current),
	      push(suspenseHandlerStackCursor, fiber),
	      null === shellBoundary && (shellBoundary = fiber))
	    : reuseSuspenseHandlerOnStack();
	}
	function reuseSuspenseHandlerOnStack() {
	  push(suspenseStackCursor, suspenseStackCursor.current);
	  push(suspenseHandlerStackCursor, suspenseHandlerStackCursor.current);
	}
	function popSuspenseHandler(fiber) {
	  pop(suspenseHandlerStackCursor);
	  shellBoundary === fiber && (shellBoundary = null);
	  pop(suspenseStackCursor);
	}
	var suspenseStackCursor = createCursor(0);
	function pushSuspenseListContext(fiber, newContext) {
	  push(suspenseHandlerStackCursor, suspenseHandlerStackCursor.current);
	  push(suspenseStackCursor, newContext);
	}
	function popSuspenseListContext(fiber) {
	  pop(suspenseStackCursor);
	  pop(suspenseHandlerStackCursor);
	  shellBoundary === fiber && (shellBoundary = null);
	}
	function findFirstSuspended(row) {
	  for (var node = row; null !== node; ) {
	    if (13 === node.tag) {
	      var state = node.memoizedState;
	      if (
	        null !== state &&
	        ((state = state.dehydrated),
	        null === state ||
	          isSuspenseInstancePending(state) ||
	          isSuspenseInstanceFallback(state))
	      )
	        return node;
	    } else if (
	      19 === node.tag &&
	      "independent" !== node.memoizedProps.revealOrder
	    ) {
	      if (0 !== (node.flags & 128)) return node;
	    } else if (null !== node.child) {
	      node.child.return = node;
	      node = node.child;
	      continue;
	    }
	    if (node === row) break;
	    for (; null === node.sibling; ) {
	      if (null === node.return || node.return === row) return null;
	      node = node.return;
	    }
	    node.sibling.return = node.return;
	    node = node.sibling;
	  }
	  return null;
	}
	var renderLanes = 0,
	  currentlyRenderingFiber = null,
	  currentHook = null,
	  workInProgressHook = null,
	  didScheduleRenderPhaseUpdate = false,
	  didScheduleRenderPhaseUpdateDuringThisPass = false,
	  shouldDoubleInvokeUserFnsInHooksDEV = false,
	  localIdCounter = 0,
	  thenableIndexCounter = 0,
	  thenableState = null,
	  globalClientIdCounter = 0;
	function throwInvalidHookError() {
	  throw Error(formatProdErrorMessage(321));
	}
	function areHookInputsEqual(nextDeps, prevDeps) {
	  if (null === prevDeps) return false;
	  for (var i = 0; i < prevDeps.length && i < nextDeps.length; i++)
	    if (!objectIs(nextDeps[i], prevDeps[i])) return false;
	  return true;
	}
	function renderWithHooks(
	  current,
	  workInProgress,
	  Component,
	  props,
	  secondArg,
	  nextRenderLanes
	) {
	  renderLanes = nextRenderLanes;
	  currentlyRenderingFiber = workInProgress;
	  workInProgress.memoizedState = null;
	  workInProgress.updateQueue = null;
	  workInProgress.lanes = 0;
	  ReactSharedInternals.H =
	    null === current || null === current.memoizedState
	      ? HooksDispatcherOnMount
	      : HooksDispatcherOnUpdate;
	  shouldDoubleInvokeUserFnsInHooksDEV = false;
	  nextRenderLanes = Component(props, secondArg);
	  shouldDoubleInvokeUserFnsInHooksDEV = false;
	  didScheduleRenderPhaseUpdateDuringThisPass &&
	    (nextRenderLanes = renderWithHooksAgain(
	      workInProgress,
	      Component,
	      props,
	      secondArg
	    ));
	  finishRenderingHooks(current);
	  return nextRenderLanes;
	}
	function finishRenderingHooks(current) {
	  ReactSharedInternals.H = ContextOnlyDispatcher;
	  var didRenderTooFewHooks = null !== currentHook && null !== currentHook.next;
	  renderLanes = 0;
	  workInProgressHook = currentHook = currentlyRenderingFiber = null;
	  didScheduleRenderPhaseUpdate = false;
	  thenableIndexCounter = 0;
	  thenableState = null;
	  if (didRenderTooFewHooks) throw Error(formatProdErrorMessage(300));
	  null === current ||
	    didReceiveUpdate ||
	    ((current = current.dependencies),
	    null !== current &&
	      checkIfContextChanged(current) &&
	      (didReceiveUpdate = true));
	}
	function renderWithHooksAgain(workInProgress, Component, props, secondArg) {
	  currentlyRenderingFiber = workInProgress;
	  var numberOfReRenders = 0;
	  do {
	    didScheduleRenderPhaseUpdateDuringThisPass && (thenableState = null);
	    thenableIndexCounter = 0;
	    didScheduleRenderPhaseUpdateDuringThisPass = false;
	    if (25 <= numberOfReRenders) throw Error(formatProdErrorMessage(301));
	    numberOfReRenders += 1;
	    workInProgressHook = currentHook = null;
	    if (null != workInProgress.updateQueue) {
	      var children = workInProgress.updateQueue;
	      children.lastEffect = null;
	      children.events = null;
	      children.stores = null;
	      null != children.memoCache && (children.memoCache.index = 0);
	    }
	    ReactSharedInternals.H = HooksDispatcherOnRerender;
	    children = Component(props, secondArg);
	  } while (didScheduleRenderPhaseUpdateDuringThisPass);
	  return children;
	}
	function TransitionAwareHostComponent() {
	  var dispatcher = ReactSharedInternals.H,
	    maybeThenable = dispatcher.useState()[0];
	  maybeThenable =
	    "function" === typeof maybeThenable.then
	      ? useThenable(maybeThenable)
	      : maybeThenable;
	  dispatcher = dispatcher.useState()[0];
	  (null !== currentHook ? currentHook.memoizedState : null) !== dispatcher &&
	    (currentlyRenderingFiber.flags |= 1024);
	  return maybeThenable;
	}
	function checkDidRenderIdHook() {
	  var didRenderIdHook = 0 !== localIdCounter;
	  localIdCounter = 0;
	  return didRenderIdHook;
	}
	function bailoutHooks(current, workInProgress, lanes) {
	  workInProgress.updateQueue = current.updateQueue;
	  workInProgress.flags &= -2053;
	  current.lanes &= ~lanes;
	}
	function resetHooksOnUnwind(workInProgress) {
	  if (didScheduleRenderPhaseUpdate) {
	    for (
	      workInProgress = workInProgress.memoizedState;
	      null !== workInProgress;

	    ) {
	      var queue = workInProgress.queue;
	      null !== queue && (queue.pending = null);
	      workInProgress = workInProgress.next;
	    }
	    didScheduleRenderPhaseUpdate = false;
	  }
	  renderLanes = 0;
	  workInProgressHook = currentHook = currentlyRenderingFiber = null;
	  didScheduleRenderPhaseUpdateDuringThisPass = false;
	  thenableIndexCounter = localIdCounter = 0;
	  thenableState = null;
	}
	function mountWorkInProgressHook() {
	  var hook = {
	    memoizedState: null,
	    baseState: null,
	    baseQueue: null,
	    queue: null,
	    next: null
	  };
	  null === workInProgressHook
	    ? (currentlyRenderingFiber.memoizedState = workInProgressHook = hook)
	    : (workInProgressHook = workInProgressHook.next = hook);
	  return workInProgressHook;
	}
	function updateWorkInProgressHook() {
	  if (null === currentHook) {
	    var nextCurrentHook = currentlyRenderingFiber.alternate;
	    nextCurrentHook =
	      null !== nextCurrentHook ? nextCurrentHook.memoizedState : null;
	  } else nextCurrentHook = currentHook.next;
	  var nextWorkInProgressHook =
	    null === workInProgressHook
	      ? currentlyRenderingFiber.memoizedState
	      : workInProgressHook.next;
	  if (null !== nextWorkInProgressHook)
	    (workInProgressHook = nextWorkInProgressHook),
	      (currentHook = nextCurrentHook);
	  else {
	    if (null === nextCurrentHook) {
	      if (null === currentlyRenderingFiber.alternate)
	        throw Error(formatProdErrorMessage(467));
	      throw Error(formatProdErrorMessage(310));
	    }
	    currentHook = nextCurrentHook;
	    nextCurrentHook = {
	      memoizedState: currentHook.memoizedState,
	      baseState: currentHook.baseState,
	      baseQueue: currentHook.baseQueue,
	      queue: currentHook.queue,
	      next: null
	    };
	    null === workInProgressHook
	      ? (currentlyRenderingFiber.memoizedState = workInProgressHook =
	          nextCurrentHook)
	      : (workInProgressHook = workInProgressHook.next = nextCurrentHook);
	  }
	  return workInProgressHook;
	}
	function createFunctionComponentUpdateQueue() {
	  return { lastEffect: null, events: null, stores: null, memoCache: null };
	}
	function useThenable(thenable) {
	  var index = thenableIndexCounter;
	  thenableIndexCounter += 1;
	  null === thenableState && (thenableState = []);
	  thenable = trackUsedThenable(thenableState, thenable, index);
	  index = currentlyRenderingFiber;
	  null ===
	    (null === workInProgressHook
	      ? index.memoizedState
	      : workInProgressHook.next) &&
	    ((index = index.alternate),
	    (ReactSharedInternals.H =
	      null === index || null === index.memoizedState
	        ? HooksDispatcherOnMount
	        : HooksDispatcherOnUpdate));
	  return thenable;
	}
	function use(usable) {
	  if (null !== usable && "object" === typeof usable) {
	    if ("function" === typeof usable.then) return useThenable(usable);
	    if (usable.$$typeof === REACT_RECOVERABLE_TYPE) return;
	    if (usable.$$typeof === REACT_CONTEXT_TYPE) return readContext(usable);
	  }
	  throw Error(formatProdErrorMessage(438, String(usable)));
	}
	function useMemoCache(size) {
	  var memoCache = null,
	    updateQueue = currentlyRenderingFiber.updateQueue;
	  null !== updateQueue && (memoCache = updateQueue.memoCache);
	  if (null == memoCache) {
	    var current = currentlyRenderingFiber.alternate;
	    null !== current &&
	      ((current = current.updateQueue),
	      null !== current &&
	        ((current = current.memoCache),
	        null != current &&
	          (memoCache = {
	            data: current.data.map(function (array) {
	              return array.slice();
	            }),
	            index: 0
	          })));
	  }
	  null == memoCache && (memoCache = { data: [], index: 0 });
	  null === updateQueue &&
	    ((updateQueue = createFunctionComponentUpdateQueue()),
	    (currentlyRenderingFiber.updateQueue = updateQueue));
	  updateQueue.memoCache = memoCache;
	  updateQueue = memoCache.data[memoCache.index];
	  if (void 0 === updateQueue)
	    for (
	      updateQueue = memoCache.data[memoCache.index] = Array(size), current = 0;
	      current < size;
	      current++
	    )
	      updateQueue[current] = REACT_MEMO_CACHE_SENTINEL;
	  memoCache.index++;
	  return updateQueue;
	}
	function basicStateReducer(state, action) {
	  return "function" === typeof action ? action(state) : action;
	}
	function updateReducer(reducer) {
	  var hook = updateWorkInProgressHook();
	  return updateReducerImpl(hook, currentHook, reducer);
	}
	function updateReducerImpl(hook, current, reducer) {
	  var queue = hook.queue;
	  if (null === queue) throw Error(formatProdErrorMessage(311));
	  queue.lastRenderedReducer = reducer;
	  var baseQueue = hook.baseQueue,
	    pendingQueue = queue.pending;
	  if (null !== pendingQueue) {
	    if (null !== baseQueue) {
	      var baseFirst = baseQueue.next;
	      baseQueue.next = pendingQueue.next;
	      pendingQueue.next = baseFirst;
	    }
	    current.baseQueue = baseQueue = pendingQueue;
	    queue.pending = null;
	  }
	  pendingQueue = hook.baseState;
	  if (null === baseQueue) hook.memoizedState = pendingQueue;
	  else {
	    current = baseQueue.next;
	    var newBaseQueueFirst = (baseFirst = null),
	      newBaseQueueLast = null,
	      update = current,
	      didReadFromEntangledAsyncAction$64 = false;
	    do {
	      var updateLane = update.lane & -536870913;
	      if (
	        updateLane !== update.lane
	          ? (workInProgressRootRenderLanes & updateLane) === updateLane
	          : (renderLanes & updateLane) === updateLane
	      ) {
	        var revertLane = update.revertLane;
	        if (0 === revertLane)
	          null !== newBaseQueueLast &&
	            (newBaseQueueLast = newBaseQueueLast.next =
	              {
	                lane: 0,
	                revertLane: 0,
	                gesture: null,
	                action: update.action,
	                hasEagerState: update.hasEagerState,
	                eagerState: update.eagerState,
	                next: null
	              }),
	            updateLane === currentEntangledLane &&
	              (didReadFromEntangledAsyncAction$64 = true);
	        else if ((renderLanes & revertLane) === revertLane) {
	          update = update.next;
	          revertLane === currentEntangledLane &&
	            (didReadFromEntangledAsyncAction$64 = true);
	          continue;
	        } else
	          (updateLane = {
	            lane: 0,
	            revertLane: update.revertLane,
	            gesture: null,
	            action: update.action,
	            hasEagerState: update.hasEagerState,
	            eagerState: update.eagerState,
	            next: null
	          }),
	            null === newBaseQueueLast
	              ? ((newBaseQueueFirst = newBaseQueueLast = updateLane),
	                (baseFirst = pendingQueue))
	              : (newBaseQueueLast = newBaseQueueLast.next = updateLane),
	            (currentlyRenderingFiber.lanes |= revertLane),
	            (workInProgressRootSkippedLanes |= revertLane);
	        updateLane = update.action;
	        shouldDoubleInvokeUserFnsInHooksDEV &&
	          reducer(pendingQueue, updateLane);
	        pendingQueue = update.hasEagerState
	          ? update.eagerState
	          : reducer(pendingQueue, updateLane);
	      } else
	        (revertLane = {
	          lane: updateLane,
	          revertLane: update.revertLane,
	          gesture: update.gesture,
	          action: update.action,
	          hasEagerState: update.hasEagerState,
	          eagerState: update.eagerState,
	          next: null
	        }),
	          null === newBaseQueueLast
	            ? ((newBaseQueueFirst = newBaseQueueLast = revertLane),
	              (baseFirst = pendingQueue))
	            : (newBaseQueueLast = newBaseQueueLast.next = revertLane),
	          (currentlyRenderingFiber.lanes |= updateLane),
	          (workInProgressRootSkippedLanes |= updateLane);
	      update = update.next;
	    } while (null !== update && update !== current);
	    null === newBaseQueueLast
	      ? (baseFirst = pendingQueue)
	      : (newBaseQueueLast.next = newBaseQueueFirst);
	    if (
	      !objectIs(pendingQueue, hook.memoizedState) &&
	      ((didReceiveUpdate = true),
	      didReadFromEntangledAsyncAction$64 &&
	        ((reducer = currentEntangledActionThenable), null !== reducer))
	    )
	      throw reducer;
	    hook.memoizedState = pendingQueue;
	    hook.baseState = baseFirst;
	    hook.baseQueue = newBaseQueueLast;
	    queue.lastRenderedState = pendingQueue;
	  }
	  null === baseQueue && (queue.lanes = 0);
	  return [hook.memoizedState, queue.dispatch];
	}
	function rerenderReducer(reducer) {
	  var hook = updateWorkInProgressHook(),
	    queue = hook.queue;
	  if (null === queue) throw Error(formatProdErrorMessage(311));
	  queue.lastRenderedReducer = reducer;
	  var dispatch = queue.dispatch,
	    lastRenderPhaseUpdate = queue.pending,
	    newState = hook.memoizedState;
	  if (null !== lastRenderPhaseUpdate) {
	    queue.pending = null;
	    var update = (lastRenderPhaseUpdate = lastRenderPhaseUpdate.next);
	    do (newState = reducer(newState, update.action)), (update = update.next);
	    while (update !== lastRenderPhaseUpdate);
	    objectIs(newState, hook.memoizedState) || (didReceiveUpdate = true);
	    hook.memoizedState = newState;
	    null === hook.baseQueue && (hook.baseState = newState);
	    queue.lastRenderedState = newState;
	  }
	  return [newState, dispatch];
	}
	function updateSyncExternalStore(subscribe, getSnapshot, getServerSnapshot) {
	  var fiber = currentlyRenderingFiber,
	    hook = updateWorkInProgressHook(),
	    isHydrating$jscomp$0 = isHydrating;
	  if (isHydrating$jscomp$0) {
	    if (void 0 === getServerSnapshot) throw Error(formatProdErrorMessage(407));
	    getServerSnapshot = getServerSnapshot();
	  } else getServerSnapshot = getSnapshot();
	  var snapshotChanged = !objectIs(
	    (currentHook || hook).memoizedState,
	    getServerSnapshot
	  );
	  snapshotChanged &&
	    ((hook.memoizedState = getServerSnapshot), (didReceiveUpdate = true));
	  hook = hook.queue;
	  updateEffect(subscribeToStore.bind(null, fiber, hook, subscribe), [
	    subscribe
	  ]);
	  subscribe =
	    hook.getSnapshot !== getSnapshot ||
	    snapshotChanged ||
	    (null !== workInProgressHook &&
	      0 !== (workInProgressHook.memoizedState.tag & 1));
	  pushSimpleEffect(
	    subscribe ? 9 : 8,
	    { destroy: void 0 },
	    updateStoreInstance.bind(null, fiber, hook, getServerSnapshot, getSnapshot),
	    null
	  );
	  if (subscribe) {
	    fiber.flags |= 2048;
	    if (null === workInProgressRoot) throw Error(formatProdErrorMessage(349));
	    isHydrating$jscomp$0 ||
	      0 !== (renderLanes & 127) ||
	      pushStoreConsistencyCheck(fiber, getSnapshot, getServerSnapshot);
	  }
	  return getServerSnapshot;
	}
	function pushStoreConsistencyCheck(fiber, getSnapshot, renderedSnapshot) {
	  fiber.flags |= 16384;
	  fiber = { getSnapshot: getSnapshot, value: renderedSnapshot };
	  getSnapshot = currentlyRenderingFiber.updateQueue;
	  null === getSnapshot
	    ? ((getSnapshot = createFunctionComponentUpdateQueue()),
	      (currentlyRenderingFiber.updateQueue = getSnapshot),
	      (getSnapshot.stores = [fiber]))
	    : ((renderedSnapshot = getSnapshot.stores),
	      null === renderedSnapshot
	        ? (getSnapshot.stores = [fiber])
	        : renderedSnapshot.push(fiber));
	}
	function updateStoreInstance(fiber, inst, nextSnapshot, getSnapshot) {
	  inst.value = nextSnapshot;
	  inst.getSnapshot = getSnapshot;
	  checkIfSnapshotChanged(inst) && forceStoreRerender(fiber);
	}
	function subscribeToStore(fiber, inst, subscribe) {
	  return subscribe(function () {
	    checkIfSnapshotChanged(inst) && forceStoreRerender(fiber);
	  });
	}
	function checkIfSnapshotChanged(inst) {
	  var latestGetSnapshot = inst.getSnapshot;
	  inst = inst.value;
	  try {
	    var nextValue = latestGetSnapshot();
	    return !objectIs(inst, nextValue);
	  } catch (error) {
	    return true;
	  }
	}
	function forceStoreRerender(fiber) {
	  var root = enqueueConcurrentRenderForLane(fiber, 2);
	  null !== root && scheduleUpdateOnFiber(root, fiber, 2);
	}
	function mountStateImpl(initialState) {
	  var hook = mountWorkInProgressHook();
	  if ("function" === typeof initialState) {
	    var initialStateInitializer = initialState;
	    initialState = initialStateInitializer();
	    if (shouldDoubleInvokeUserFnsInHooksDEV) {
	      setIsStrictModeForDevtools(true);
	      try {
	        initialStateInitializer();
	      } finally {
	        setIsStrictModeForDevtools(false);
	      }
	    }
	  }
	  hook.memoizedState = hook.baseState = initialState;
	  hook.queue = {
	    pending: null,
	    lanes: 0,
	    dispatch: null,
	    lastRenderedReducer: basicStateReducer,
	    lastRenderedState: initialState
	  };
	  return hook;
	}
	function updateOptimisticImpl(hook, current, passthrough, reducer) {
	  hook.baseState = passthrough;
	  return updateReducerImpl(
	    hook,
	    currentHook,
	    "function" === typeof reducer ? reducer : basicStateReducer
	  );
	}
	function dispatchActionState(
	  fiber,
	  actionQueue,
	  setPendingState,
	  setState,
	  payload
	) {
	  if (isRenderPhaseUpdate(fiber)) throw Error(formatProdErrorMessage(485));
	  fiber = actionQueue.action;
	  if (null !== fiber) {
	    var actionNode = {
	      payload: payload,
	      action: fiber,
	      next: null,
	      isTransition: true,
	      status: "pending",
	      value: null,
	      reason: null,
	      listeners: [],
	      then: function (listener) {
	        actionNode.listeners.push(listener);
	      }
	    };
	    null !== ReactSharedInternals.T
	      ? setPendingState(true)
	      : (actionNode.isTransition = false);
	    setState(actionNode);
	    setPendingState = actionQueue.pending;
	    null === setPendingState
	      ? ((actionNode.next = actionQueue.pending = actionNode),
	        runActionStateAction(actionQueue, actionNode))
	      : ((actionNode.next = setPendingState.next),
	        (actionQueue.pending = setPendingState.next = actionNode));
	  }
	}
	function runActionStateAction(actionQueue, node) {
	  var action = node.action,
	    payload = node.payload,
	    prevState = actionQueue.state;
	  if (node.isTransition) {
	    var prevTransition = ReactSharedInternals.T,
	      currentTransition = {};
	    currentTransition.types =
	      null !== prevTransition ? prevTransition.types : null;
	    ReactSharedInternals.T = currentTransition;
	    try {
	      var returnValue = action(prevState, payload),
	        onStartTransitionFinish = ReactSharedInternals.S;
	      null !== onStartTransitionFinish &&
	        onStartTransitionFinish(currentTransition, returnValue);
	      handleActionReturnValue(actionQueue, node, returnValue);
	    } catch (error) {
	      onActionError(actionQueue, node, error);
	    } finally {
	      null !== prevTransition &&
	        null !== currentTransition.types &&
	        (prevTransition.types = currentTransition.types),
	        (ReactSharedInternals.T = prevTransition);
	    }
	  } else
	    try {
	      (prevTransition = action(prevState, payload)),
	        handleActionReturnValue(actionQueue, node, prevTransition);
	    } catch (error$70) {
	      onActionError(actionQueue, node, error$70);
	    }
	}
	function handleActionReturnValue(actionQueue, node, returnValue) {
	  null !== returnValue &&
	  "object" === typeof returnValue &&
	  "function" === typeof returnValue.then
	    ? returnValue.then(
	        function (nextState) {
	          onActionSuccess(actionQueue, node, nextState);
	        },
	        function (error) {
	          return onActionError(actionQueue, node, error);
	        }
	      )
	    : onActionSuccess(actionQueue, node, returnValue);
	}
	function onActionSuccess(actionQueue, actionNode, nextState) {
	  actionNode.status = "fulfilled";
	  actionNode.value = nextState;
	  notifyActionListeners(actionNode);
	  actionQueue.state = nextState;
	  actionNode = actionQueue.pending;
	  null !== actionNode &&
	    ((nextState = actionNode.next),
	    nextState === actionNode
	      ? (actionQueue.pending = null)
	      : ((nextState = nextState.next),
	        (actionNode.next = nextState),
	        runActionStateAction(actionQueue, nextState)));
	}
	function onActionError(actionQueue, actionNode, error) {
	  var last = actionQueue.pending;
	  actionQueue.pending = null;
	  if (null !== last) {
	    last = last.next;
	    do
	      (actionNode.status = "rejected"),
	        (actionNode.reason = error),
	        notifyActionListeners(actionNode),
	        (actionNode = actionNode.next);
	    while (actionNode !== last);
	  }
	  actionQueue.action = null;
	}
	function notifyActionListeners(actionNode) {
	  actionNode = actionNode.listeners;
	  for (var i = 0; i < actionNode.length; i++) (0, actionNode[i])();
	}
	function actionStateReducer(oldState, newState) {
	  return newState;
	}
	function mountActionState(action, initialStateProp) {
	  if (isHydrating) {
	    var ssrFormState = workInProgressRoot.formState;
	    if (null !== ssrFormState) {
	      a: {
	        var JSCompiler_inline_result = currentlyRenderingFiber;
	        if (isHydrating) {
	          if (nextHydratableInstance) {
	            b: {
	              var JSCompiler_inline_result$jscomp$0 = nextHydratableInstance;
	              for (
	                var inRootOrSingleton = rootOrSingletonContext;
	                8 !== JSCompiler_inline_result$jscomp$0.nodeType;

	              ) {
	                if (!inRootOrSingleton) {
	                  JSCompiler_inline_result$jscomp$0 = null;
	                  break b;
	                }
	                JSCompiler_inline_result$jscomp$0 = getNextHydratable(
	                  JSCompiler_inline_result$jscomp$0.nextSibling
	                );
	                if (null === JSCompiler_inline_result$jscomp$0) {
	                  JSCompiler_inline_result$jscomp$0 = null;
	                  break b;
	                }
	              }
	              inRootOrSingleton = JSCompiler_inline_result$jscomp$0.data;
	              JSCompiler_inline_result$jscomp$0 =
	                "F!" === inRootOrSingleton || "F" === inRootOrSingleton
	                  ? JSCompiler_inline_result$jscomp$0
	                  : null;
	            }
	            if (JSCompiler_inline_result$jscomp$0) {
	              nextHydratableInstance = getNextHydratable(
	                JSCompiler_inline_result$jscomp$0.nextSibling
	              );
	              JSCompiler_inline_result =
	                "F!" === JSCompiler_inline_result$jscomp$0.data;
	              break a;
	            }
	          }
	          throwOnHydrationMismatch(JSCompiler_inline_result);
	        }
	        JSCompiler_inline_result = false;
	      }
	      JSCompiler_inline_result && (initialStateProp = ssrFormState[0]);
	    }
	  }
	  ssrFormState = mountWorkInProgressHook();
	  ssrFormState.memoizedState = ssrFormState.baseState = initialStateProp;
	  JSCompiler_inline_result = {
	    pending: null,
	    lanes: 0,
	    dispatch: null,
	    lastRenderedReducer: actionStateReducer,
	    lastRenderedState: initialStateProp
	  };
	  ssrFormState.queue = JSCompiler_inline_result;
	  ssrFormState = dispatchSetState.bind(
	    null,
	    currentlyRenderingFiber,
	    JSCompiler_inline_result
	  );
	  JSCompiler_inline_result.dispatch = ssrFormState;
	  JSCompiler_inline_result = mountStateImpl(false);
	  inRootOrSingleton = dispatchOptimisticSetState.bind(
	    null,
	    currentlyRenderingFiber,
	    false,
	    JSCompiler_inline_result.queue
	  );
	  JSCompiler_inline_result = mountWorkInProgressHook();
	  JSCompiler_inline_result$jscomp$0 = {
	    state: initialStateProp,
	    dispatch: null,
	    action: action,
	    pending: null
	  };
	  JSCompiler_inline_result.queue = JSCompiler_inline_result$jscomp$0;
	  ssrFormState = dispatchActionState.bind(
	    null,
	    currentlyRenderingFiber,
	    JSCompiler_inline_result$jscomp$0,
	    inRootOrSingleton,
	    ssrFormState
	  );
	  JSCompiler_inline_result$jscomp$0.dispatch = ssrFormState;
	  JSCompiler_inline_result.memoizedState = action;
	  return [initialStateProp, ssrFormState, false];
	}
	function updateActionState(action) {
	  var stateHook = updateWorkInProgressHook();
	  return updateActionStateImpl(stateHook, currentHook, action);
	}
	function updateActionStateImpl(stateHook, currentStateHook, action) {
	  currentStateHook = updateReducerImpl(
	    stateHook,
	    currentStateHook,
	    actionStateReducer
	  )[0];
	  stateHook = updateReducer(basicStateReducer)[0];
	  if (
	    "object" === typeof currentStateHook &&
	    null !== currentStateHook &&
	    "function" === typeof currentStateHook.then
	  )
	    try {
	      var state = useThenable(currentStateHook);
	    } catch (x) {
	      if (x === SuspenseException) throw SuspenseActionException;
	      throw x;
	    }
	  else state = currentStateHook;
	  currentStateHook = updateWorkInProgressHook();
	  var actionQueue = currentStateHook.queue,
	    dispatch = actionQueue.dispatch;
	  action !== currentStateHook.memoizedState &&
	    ((currentlyRenderingFiber.flags |= 2048),
	    pushSimpleEffect(
	      9,
	      { destroy: void 0 },
	      actionStateActionEffect.bind(null, actionQueue, action),
	      null
	    ));
	  return [state, dispatch, stateHook];
	}
	function actionStateActionEffect(actionQueue, action) {
	  actionQueue.action = action;
	}
	function rerenderActionState(action) {
	  var stateHook = updateWorkInProgressHook(),
	    currentStateHook = currentHook;
	  if (null !== currentStateHook)
	    return updateActionStateImpl(stateHook, currentStateHook, action);
	  updateWorkInProgressHook();
	  stateHook = stateHook.memoizedState;
	  currentStateHook = updateWorkInProgressHook();
	  var dispatch = currentStateHook.queue.dispatch;
	  currentStateHook.memoizedState = action;
	  return [stateHook, dispatch, false];
	}
	function pushSimpleEffect(tag, inst, create, deps) {
	  tag = { tag: tag, create: create, deps: deps, inst: inst, next: null };
	  inst = currentlyRenderingFiber.updateQueue;
	  null === inst &&
	    ((inst = createFunctionComponentUpdateQueue()),
	    (currentlyRenderingFiber.updateQueue = inst));
	  create = inst.lastEffect;
	  null === create
	    ? (inst.lastEffect = tag.next = tag)
	    : ((deps = create.next),
	      (create.next = tag),
	      (tag.next = deps),
	      (inst.lastEffect = tag));
	  return tag;
	}
	function updateRef() {
	  return updateWorkInProgressHook().memoizedState;
	}
	function mountEffectImpl(fiberFlags, hookFlags, create, deps) {
	  var hook = mountWorkInProgressHook();
	  currentlyRenderingFiber.flags |= fiberFlags;
	  hook.memoizedState = pushSimpleEffect(
	    1 | hookFlags,
	    { destroy: void 0 },
	    create,
	    void 0 === deps ? null : deps
	  );
	}
	function updateEffectImpl(fiberFlags, hookFlags, create, deps) {
	  var hook = updateWorkInProgressHook();
	  deps = void 0 === deps ? null : deps;
	  var inst = hook.memoizedState.inst;
	  null !== currentHook &&
	  null !== deps &&
	  areHookInputsEqual(deps, currentHook.memoizedState.deps)
	    ? (hook.memoizedState = pushSimpleEffect(hookFlags, inst, create, deps))
	    : ((currentlyRenderingFiber.flags |= fiberFlags),
	      (hook.memoizedState = pushSimpleEffect(
	        1 | hookFlags,
	        inst,
	        create,
	        deps
	      )));
	}
	function mountEffect(create, deps) {
	  mountEffectImpl(8390656, 8, create, deps);
	}
	function updateEffect(create, deps) {
	  updateEffectImpl(2048, 8, create, deps);
	}
	function useEffectEventImpl(payload) {
	  currentlyRenderingFiber.flags |= 4;
	  var componentUpdateQueue = currentlyRenderingFiber.updateQueue;
	  if (null === componentUpdateQueue)
	    (componentUpdateQueue = createFunctionComponentUpdateQueue()),
	      (currentlyRenderingFiber.updateQueue = componentUpdateQueue),
	      (componentUpdateQueue.events = [payload]);
	  else {
	    var events = componentUpdateQueue.events;
	    null === events
	      ? (componentUpdateQueue.events = [payload])
	      : events.push(payload);
	  }
	}
	function updateEvent(callback) {
	  var ref = updateWorkInProgressHook().memoizedState;
	  useEffectEventImpl({ ref: ref, nextImpl: callback });
	  return function () {
	    if (0 !== (executionContext & 2)) throw Error(formatProdErrorMessage(440));
	    return ref.impl.apply(void 0, arguments);
	  };
	}
	function updateInsertionEffect(create, deps) {
	  return updateEffectImpl(4, 2, create, deps);
	}
	function updateLayoutEffect(create, deps) {
	  return updateEffectImpl(4, 4, create, deps);
	}
	function imperativeHandleEffect(create, ref) {
	  if ("function" === typeof ref) {
	    create = create();
	    var refCleanup = ref(create);
	    return function () {
	      "function" === typeof refCleanup ? refCleanup() : ref(null);
	    };
	  }
	  if (null !== ref && void 0 !== ref)
	    return (
	      (create = create()),
	      (ref.current = create),
	      function () {
	        ref.current = null;
	      }
	    );
	}
	function updateImperativeHandle(ref, create, deps) {
	  deps = null !== deps && void 0 !== deps ? deps.concat([ref]) : null;
	  updateEffectImpl(4, 4, imperativeHandleEffect.bind(null, create, ref), deps);
	}
	function mountDebugValue() {}
	function updateCallback(callback, deps) {
	  var hook = updateWorkInProgressHook();
	  deps = void 0 === deps ? null : deps;
	  var prevState = hook.memoizedState;
	  if (null !== deps && areHookInputsEqual(deps, prevState[1]))
	    return prevState[0];
	  hook.memoizedState = [callback, deps];
	  return callback;
	}
	function updateMemo(nextCreate, deps) {
	  var hook = updateWorkInProgressHook();
	  deps = void 0 === deps ? null : deps;
	  var prevState = hook.memoizedState;
	  if (null !== deps && areHookInputsEqual(deps, prevState[1]))
	    return prevState[0];
	  prevState = nextCreate();
	  if (shouldDoubleInvokeUserFnsInHooksDEV) {
	    setIsStrictModeForDevtools(true);
	    try {
	      nextCreate();
	    } finally {
	      setIsStrictModeForDevtools(false);
	    }
	  }
	  hook.memoizedState = [prevState, deps];
	  return prevState;
	}
	function mountDeferredValueImpl(hook, value, initialValue) {
	  if (
	    void 0 === initialValue ||
	    (0 !== (renderLanes & 1073741824) &&
	      0 === (workInProgressRootRenderLanes & 261930))
	  )
	    return (hook.memoizedState = value);
	  hook.memoizedState = initialValue;
	  hook = requestDeferredLane();
	  currentlyRenderingFiber.lanes |= hook;
	  workInProgressRootSkippedLanes |= hook;
	  return initialValue;
	}
	function updateDeferredValueImpl(hook, prevValue, value, initialValue) {
	  if (objectIs(value, prevValue)) return value;
	  if (null !== currentTreeHiddenStackCursor.current)
	    return (
	      (hook = mountDeferredValueImpl(hook, value, initialValue)),
	      objectIs(hook, prevValue) || (didReceiveUpdate = true),
	      hook
	    );
	  if (
	    0 === (renderLanes & 106) ||
	    (0 !== (renderLanes & 1073741824) &&
	      0 === (workInProgressRootRenderLanes & 261930))
	  )
	    return (didReceiveUpdate = true), (hook.memoizedState = value);
	  hook = requestDeferredLane();
	  currentlyRenderingFiber.lanes |= hook;
	  workInProgressRootSkippedLanes |= hook;
	  return prevValue;
	}
	function startTransition(fiber, queue, pendingState, finishedState, callback) {
	  var previousPriority = ReactDOMSharedInternals.p;
	  ReactDOMSharedInternals.p =
	    0 !== previousPriority && 8 > previousPriority ? previousPriority : 8;
	  var prevTransition = ReactSharedInternals.T,
	    currentTransition = {};
	  currentTransition.types =
	    null !== prevTransition ? prevTransition.types : null;
	  ReactSharedInternals.T = currentTransition;
	  dispatchOptimisticSetState(fiber, false, queue, pendingState);
	  try {
	    var returnValue = callback(),
	      onStartTransitionFinish = ReactSharedInternals.S;
	    null !== onStartTransitionFinish &&
	      onStartTransitionFinish(currentTransition, returnValue);
	    if (
	      null !== returnValue &&
	      "object" === typeof returnValue &&
	      "function" === typeof returnValue.then
	    ) {
	      var thenableForFinishedState = chainThenableValue(
	        returnValue,
	        finishedState
	      );
	      dispatchSetStateInternal(
	        fiber,
	        queue,
	        thenableForFinishedState,
	        requestUpdateLane(fiber)
	      );
	    } else
	      dispatchSetStateInternal(
	        fiber,
	        queue,
	        finishedState,
	        requestUpdateLane(fiber)
	      );
	  } catch (error) {
	    dispatchSetStateInternal(
	      fiber,
	      queue,
	      { then: function () {}, status: "rejected", reason: error },
	      requestUpdateLane()
	    );
	  } finally {
	    (ReactDOMSharedInternals.p = previousPriority),
	      null !== prevTransition &&
	        null !== currentTransition.types &&
	        (prevTransition.types = currentTransition.types),
	      (ReactSharedInternals.T = prevTransition);
	  }
	}
	function noop() {}
	function startHostTransition(formFiber, pendingState, action, formData) {
	  if (5 !== formFiber.tag) throw Error(formatProdErrorMessage(476));
	  var queue = ensureFormComponentIsStateful(formFiber).queue;
	  startTransition(
	    formFiber,
	    queue,
	    pendingState,
	    sharedNotPendingObject,
	    null === action
	      ? noop
	      : function () {
	          requestFormReset$1(formFiber);
	          return action(formData);
	        }
	  );
	}
	function ensureFormComponentIsStateful(formFiber) {
	  var existingStateHook = formFiber.memoizedState;
	  if (null !== existingStateHook) return existingStateHook;
	  existingStateHook = {
	    memoizedState: sharedNotPendingObject,
	    baseState: sharedNotPendingObject,
	    baseQueue: null,
	    queue: {
	      pending: null,
	      lanes: 0,
	      dispatch: null,
	      lastRenderedReducer: basicStateReducer,
	      lastRenderedState: sharedNotPendingObject
	    },
	    next: null
	  };
	  var initialResetState = {};
	  existingStateHook.next = {
	    memoizedState: initialResetState,
	    baseState: initialResetState,
	    baseQueue: null,
	    queue: {
	      pending: null,
	      lanes: 0,
	      dispatch: null,
	      lastRenderedReducer: basicStateReducer,
	      lastRenderedState: initialResetState
	    },
	    next: null
	  };
	  formFiber.memoizedState = existingStateHook;
	  formFiber = formFiber.alternate;
	  null !== formFiber && (formFiber.memoizedState = existingStateHook);
	  return existingStateHook;
	}
	function requestFormReset$1(formFiber) {
	  var stateHook = ensureFormComponentIsStateful(formFiber);
	  null === stateHook.next && (stateHook = formFiber.alternate.memoizedState);
	  dispatchSetStateInternal(
	    formFiber,
	    stateHook.next.queue,
	    {},
	    requestUpdateLane()
	  );
	}
	function useHostTransitionStatus() {
	  return readContext(HostTransitionContext);
	}
	function updateId() {
	  return updateWorkInProgressHook().memoizedState;
	}
	function updateRefresh() {
	  return updateWorkInProgressHook().memoizedState;
	}
	function refreshCache(fiber) {
	  for (var provider = fiber.return; null !== provider; ) {
	    switch (provider.tag) {
	      case 24:
	      case 3:
	        var lane = requestUpdateLane();
	        fiber = createUpdate(lane);
	        var root$73 = enqueueUpdate(provider, fiber, lane);
	        null !== root$73 &&
	          (scheduleUpdateOnFiber(root$73, provider, lane),
	          entangleTransitions(root$73, provider, lane));
	        provider = { cache: createCache() };
	        fiber.payload = provider;
	        return;
	    }
	    provider = provider.return;
	  }
	}
	function dispatchReducerAction(fiber, queue, action) {
	  var lane = requestUpdateLane();
	  action = {
	    lane: lane,
	    revertLane: 0,
	    gesture: null,
	    action: action,
	    hasEagerState: false,
	    eagerState: null,
	    next: null
	  };
	  isRenderPhaseUpdate(fiber)
	    ? enqueueRenderPhaseUpdate(queue, action)
	    : ((action = enqueueConcurrentHookUpdate(fiber, queue, action, lane)),
	      null !== action &&
	        (scheduleUpdateOnFiber(action, fiber, lane),
	        entangleTransitionUpdate(action, queue, lane)));
	}
	function dispatchSetState(fiber, queue, action) {
	  var lane = requestUpdateLane();
	  dispatchSetStateInternal(fiber, queue, action, lane);
	}
	function dispatchSetStateInternal(fiber, queue, action, lane) {
	  var update = {
	    lane: lane,
	    revertLane: 0,
	    gesture: null,
	    action: action,
	    hasEagerState: false,
	    eagerState: null,
	    next: null
	  };
	  if (isRenderPhaseUpdate(fiber)) enqueueRenderPhaseUpdate(queue, update);
	  else {
	    var alternate = fiber.alternate;
	    if (
	      0 === fiber.lanes &&
	      (null === alternate || 0 === alternate.lanes) &&
	      ((alternate = queue.lastRenderedReducer), null !== alternate)
	    )
	      try {
	        var currentState = queue.lastRenderedState,
	          eagerState = alternate(currentState, action);
	        update.hasEagerState = !0;
	        update.eagerState = eagerState;
	        if (objectIs(eagerState, currentState))
	          return (
	            enqueueUpdate$1(fiber, queue, update, 0),
	            null === workInProgressRoot && finishQueueingConcurrentUpdates(),
	            !1
	          );
	      } catch (error) {
	      } finally {
	      }
	    action = enqueueConcurrentHookUpdate(fiber, queue, update, lane);
	    if (null !== action)
	      return (
	        scheduleUpdateOnFiber(action, fiber, lane),
	        entangleTransitionUpdate(action, queue, lane),
	        true
	      );
	  }
	  return false;
	}
	function dispatchOptimisticSetState(fiber, throwIfDuringRender, queue, action) {
	  action = {
	    lane: 2,
	    revertLane: requestTransitionLane(),
	    gesture: null,
	    action: action,
	    hasEagerState: false,
	    eagerState: null,
	    next: null
	  };
	  if (isRenderPhaseUpdate(fiber)) {
	    if (throwIfDuringRender) throw Error(formatProdErrorMessage(479));
	  } else
	    (throwIfDuringRender = enqueueConcurrentHookUpdate(
	      fiber,
	      queue,
	      action,
	      2
	    )),
	      null !== throwIfDuringRender &&
	        scheduleUpdateOnFiber(throwIfDuringRender, fiber, 2);
	}
	function isRenderPhaseUpdate(fiber) {
	  var alternate = fiber.alternate;
	  return (
	    fiber === currentlyRenderingFiber ||
	    (null !== alternate && alternate === currentlyRenderingFiber)
	  );
	}
	function enqueueRenderPhaseUpdate(queue, update) {
	  didScheduleRenderPhaseUpdateDuringThisPass = didScheduleRenderPhaseUpdate =
	    true;
	  var pending = queue.pending;
	  null === pending
	    ? (update.next = update)
	    : ((update.next = pending.next), (pending.next = update));
	  queue.pending = update;
	}
	function entangleTransitionUpdate(root, queue, lane) {
	  if (0 !== (lane & 4194048)) {
	    var queueLanes = queue.lanes;
	    queueLanes &= root.pendingLanes;
	    lane |= queueLanes;
	    queue.lanes = lane;
	    markRootEntangled(root, lane);
	  }
	}
	var ContextOnlyDispatcher = {
	    readContext: readContext,
	    use: use,
	    useCallback: throwInvalidHookError,
	    useContext: throwInvalidHookError,
	    useEffect: throwInvalidHookError,
	    useImperativeHandle: throwInvalidHookError,
	    useLayoutEffect: throwInvalidHookError,
	    useInsertionEffect: throwInvalidHookError,
	    useMemo: throwInvalidHookError,
	    useReducer: throwInvalidHookError,
	    useRef: throwInvalidHookError,
	    useState: throwInvalidHookError,
	    useDebugValue: throwInvalidHookError,
	    useDeferredValue: throwInvalidHookError,
	    useTransition: throwInvalidHookError,
	    useSyncExternalStore: throwInvalidHookError,
	    useId: throwInvalidHookError,
	    useHostTransitionStatus: throwInvalidHookError,
	    useFormState: throwInvalidHookError,
	    useActionState: throwInvalidHookError,
	    useOptimistic: throwInvalidHookError,
	    useMemoCache: throwInvalidHookError,
	    useCacheRefresh: throwInvalidHookError,
	    useEffectEvent: throwInvalidHookError
	  },
	  HooksDispatcherOnMount = {
	    readContext: readContext,
	    use: use,
	    useCallback: function (callback, deps) {
	      mountWorkInProgressHook().memoizedState = [
	        callback,
	        void 0 === deps ? null : deps
	      ];
	      return callback;
	    },
	    useContext: readContext,
	    useEffect: mountEffect,
	    useImperativeHandle: function (ref, create, deps) {
	      deps = null !== deps && void 0 !== deps ? deps.concat([ref]) : null;
	      mountEffectImpl(
	        4194308,
	        4,
	        imperativeHandleEffect.bind(null, create, ref),
	        deps
	      );
	    },
	    useLayoutEffect: function (create, deps) {
	      return mountEffectImpl(4194308, 4, create, deps);
	    },
	    useInsertionEffect: function (create, deps) {
	      mountEffectImpl(4, 2, create, deps);
	    },
	    useMemo: function (nextCreate, deps) {
	      var hook = mountWorkInProgressHook();
	      deps = void 0 === deps ? null : deps;
	      var nextValue = nextCreate();
	      if (shouldDoubleInvokeUserFnsInHooksDEV) {
	        setIsStrictModeForDevtools(true);
	        try {
	          nextCreate();
	        } finally {
	          setIsStrictModeForDevtools(false);
	        }
	      }
	      hook.memoizedState = [nextValue, deps];
	      return nextValue;
	    },
	    useReducer: function (reducer, initialArg, init) {
	      var hook = mountWorkInProgressHook();
	      if (void 0 !== init) {
	        var initialState = init(initialArg);
	        if (shouldDoubleInvokeUserFnsInHooksDEV) {
	          setIsStrictModeForDevtools(true);
	          try {
	            init(initialArg);
	          } finally {
	            setIsStrictModeForDevtools(false);
	          }
	        }
	      } else initialState = initialArg;
	      hook.memoizedState = hook.baseState = initialState;
	      reducer = {
	        pending: null,
	        lanes: 0,
	        dispatch: null,
	        lastRenderedReducer: reducer,
	        lastRenderedState: initialState
	      };
	      hook.queue = reducer;
	      reducer = reducer.dispatch = dispatchReducerAction.bind(
	        null,
	        currentlyRenderingFiber,
	        reducer
	      );
	      return [hook.memoizedState, reducer];
	    },
	    useRef: function (initialValue) {
	      var hook = mountWorkInProgressHook();
	      initialValue = { current: initialValue };
	      return (hook.memoizedState = initialValue);
	    },
	    useState: function (initialState) {
	      initialState = mountStateImpl(initialState);
	      var queue = initialState.queue,
	        dispatch = dispatchSetState.bind(null, currentlyRenderingFiber, queue);
	      queue.dispatch = dispatch;
	      return [initialState.memoizedState, dispatch];
	    },
	    useDebugValue: mountDebugValue,
	    useDeferredValue: function (value, initialValue) {
	      var hook = mountWorkInProgressHook();
	      return mountDeferredValueImpl(hook, value, initialValue);
	    },
	    useTransition: function () {
	      var stateHook = mountStateImpl(false);
	      stateHook = startTransition.bind(
	        null,
	        currentlyRenderingFiber,
	        stateHook.queue,
	        true,
	        false
	      );
	      mountWorkInProgressHook().memoizedState = stateHook;
	      return [false, stateHook];
	    },
	    useSyncExternalStore: function (subscribe, getSnapshot, getServerSnapshot) {
	      var fiber = currentlyRenderingFiber,
	        hook = mountWorkInProgressHook();
	      if (isHydrating) {
	        if (void 0 === getServerSnapshot)
	          throw Error(formatProdErrorMessage(407));
	        getServerSnapshot = getServerSnapshot();
	      } else {
	        getServerSnapshot = getSnapshot();
	        if (null === workInProgressRoot)
	          throw Error(formatProdErrorMessage(349));
	        0 !== (workInProgressRootRenderLanes & 127) ||
	          pushStoreConsistencyCheck(fiber, getSnapshot, getServerSnapshot);
	      }
	      hook.memoizedState = getServerSnapshot;
	      var inst = { value: getServerSnapshot, getSnapshot: getSnapshot };
	      hook.queue = inst;
	      mountEffect(subscribeToStore.bind(null, fiber, inst, subscribe), [
	        subscribe
	      ]);
	      fiber.flags |= 2048;
	      pushSimpleEffect(
	        9,
	        { destroy: void 0 },
	        updateStoreInstance.bind(
	          null,
	          fiber,
	          inst,
	          getServerSnapshot,
	          getSnapshot
	        ),
	        null
	      );
	      return getServerSnapshot;
	    },
	    useId: function () {
	      var hook = mountWorkInProgressHook(),
	        identifierPrefix = workInProgressRoot.identifierPrefix;
	      if (isHydrating) {
	        var JSCompiler_inline_result = treeContextOverflow;
	        var idWithLeadingBit = treeContextId;
	        JSCompiler_inline_result =
	          (
	            idWithLeadingBit & ~(1 << (32 - clz32(idWithLeadingBit) - 1))
	          ).toString(32) + JSCompiler_inline_result;
	        identifierPrefix =
	          "_" + identifierPrefix + "R_" + JSCompiler_inline_result;
	        JSCompiler_inline_result = localIdCounter++;
	        0 < JSCompiler_inline_result &&
	          (identifierPrefix += "H" + JSCompiler_inline_result.toString(32));
	        identifierPrefix += "_";
	      } else
	        (JSCompiler_inline_result = globalClientIdCounter++),
	          (identifierPrefix =
	            "_" +
	            identifierPrefix +
	            "r_" +
	            JSCompiler_inline_result.toString(32) +
	            "_");
	      return (hook.memoizedState = identifierPrefix);
	    },
	    useHostTransitionStatus: useHostTransitionStatus,
	    useFormState: mountActionState,
	    useActionState: mountActionState,
	    useOptimistic: function (passthrough) {
	      var hook = mountWorkInProgressHook();
	      hook.memoizedState = hook.baseState = passthrough;
	      var queue = {
	        pending: null,
	        lanes: 0,
	        dispatch: null,
	        lastRenderedReducer: null,
	        lastRenderedState: null
	      };
	      hook.queue = queue;
	      hook = dispatchOptimisticSetState.bind(
	        null,
	        currentlyRenderingFiber,
	        true,
	        queue
	      );
	      queue.dispatch = hook;
	      return [passthrough, hook];
	    },
	    useMemoCache: useMemoCache,
	    useCacheRefresh: function () {
	      return (mountWorkInProgressHook().memoizedState = refreshCache.bind(
	        null,
	        currentlyRenderingFiber
	      ));
	    },
	    useEffectEvent: function (callback) {
	      var hook = mountWorkInProgressHook(),
	        ref = { impl: callback };
	      hook.memoizedState = ref;
	      return function () {
	        if (0 !== (executionContext & 2))
	          throw Error(formatProdErrorMessage(440));
	        return ref.impl.apply(void 0, arguments);
	      };
	    }
	  },
	  HooksDispatcherOnUpdate = {
	    readContext: readContext,
	    use: use,
	    useCallback: updateCallback,
	    useContext: readContext,
	    useEffect: updateEffect,
	    useImperativeHandle: updateImperativeHandle,
	    useInsertionEffect: updateInsertionEffect,
	    useLayoutEffect: updateLayoutEffect,
	    useMemo: updateMemo,
	    useReducer: updateReducer,
	    useRef: updateRef,
	    useState: function () {
	      return updateReducer(basicStateReducer);
	    },
	    useDebugValue: mountDebugValue,
	    useDeferredValue: function (value, initialValue) {
	      var hook = updateWorkInProgressHook();
	      return updateDeferredValueImpl(
	        hook,
	        currentHook.memoizedState,
	        value,
	        initialValue
	      );
	    },
	    useTransition: function () {
	      var booleanOrThenable = updateReducer(basicStateReducer)[0],
	        start = updateWorkInProgressHook().memoizedState;
	      return [
	        "boolean" === typeof booleanOrThenable
	          ? booleanOrThenable
	          : useThenable(booleanOrThenable),
	        start
	      ];
	    },
	    useSyncExternalStore: updateSyncExternalStore,
	    useId: updateId,
	    useHostTransitionStatus: useHostTransitionStatus,
	    useFormState: updateActionState,
	    useActionState: updateActionState,
	    useOptimistic: function (passthrough, reducer) {
	      var hook = updateWorkInProgressHook();
	      return updateOptimisticImpl(hook, currentHook, passthrough, reducer);
	    },
	    useMemoCache: useMemoCache,
	    useCacheRefresh: updateRefresh,
	    useEffectEvent: updateEvent
	  },
	  HooksDispatcherOnRerender = {
	    readContext: readContext,
	    use: use,
	    useCallback: updateCallback,
	    useContext: readContext,
	    useEffect: updateEffect,
	    useImperativeHandle: updateImperativeHandle,
	    useInsertionEffect: updateInsertionEffect,
	    useLayoutEffect: updateLayoutEffect,
	    useMemo: updateMemo,
	    useReducer: rerenderReducer,
	    useRef: updateRef,
	    useState: function () {
	      return rerenderReducer(basicStateReducer);
	    },
	    useDebugValue: mountDebugValue,
	    useDeferredValue: function (value, initialValue) {
	      var hook = updateWorkInProgressHook();
	      return null === currentHook
	        ? mountDeferredValueImpl(hook, value, initialValue)
	        : updateDeferredValueImpl(
	            hook,
	            currentHook.memoizedState,
	            value,
	            initialValue
	          );
	    },
	    useTransition: function () {
	      var booleanOrThenable = rerenderReducer(basicStateReducer)[0],
	        start = updateWorkInProgressHook().memoizedState;
	      return [
	        "boolean" === typeof booleanOrThenable
	          ? booleanOrThenable
	          : useThenable(booleanOrThenable),
	        start
	      ];
	    },
	    useSyncExternalStore: updateSyncExternalStore,
	    useId: updateId,
	    useHostTransitionStatus: useHostTransitionStatus,
	    useFormState: rerenderActionState,
	    useActionState: rerenderActionState,
	    useOptimistic: function (passthrough, reducer) {
	      var hook = updateWorkInProgressHook();
	      if (null !== currentHook)
	        return updateOptimisticImpl(hook, currentHook, passthrough, reducer);
	      hook.baseState = passthrough;
	      return [passthrough, hook.queue.dispatch];
	    },
	    useMemoCache: useMemoCache,
	    useCacheRefresh: updateRefresh,
	    useEffectEvent: updateEvent
	  };
	function applyDerivedStateFromProps(
	  workInProgress,
	  ctor,
	  getDerivedStateFromProps,
	  nextProps
	) {
	  ctor = workInProgress.memoizedState;
	  getDerivedStateFromProps = getDerivedStateFromProps(nextProps, ctor);
	  getDerivedStateFromProps =
	    null === getDerivedStateFromProps || void 0 === getDerivedStateFromProps
	      ? ctor
	      : assign({}, ctor, getDerivedStateFromProps);
	  workInProgress.memoizedState = getDerivedStateFromProps;
	  0 === workInProgress.lanes &&
	    (workInProgress.updateQueue.baseState = getDerivedStateFromProps);
	}
	var classComponentUpdater = {
	  enqueueSetState: function (inst, payload, callback) {
	    inst = inst._reactInternals;
	    var lane = requestUpdateLane(),
	      update = createUpdate(lane);
	    update.payload = payload;
	    void 0 !== callback && null !== callback && (update.callback = callback);
	    payload = enqueueUpdate(inst, update, lane);
	    null !== payload &&
	      (scheduleUpdateOnFiber(payload, inst, lane),
	      entangleTransitions(payload, inst, lane));
	  },
	  enqueueReplaceState: function (inst, payload, callback) {
	    inst = inst._reactInternals;
	    var lane = requestUpdateLane(),
	      update = createUpdate(lane);
	    update.tag = 1;
	    update.payload = payload;
	    void 0 !== callback && null !== callback && (update.callback = callback);
	    payload = enqueueUpdate(inst, update, lane);
	    null !== payload &&
	      (scheduleUpdateOnFiber(payload, inst, lane),
	      entangleTransitions(payload, inst, lane));
	  },
	  enqueueForceUpdate: function (inst, callback) {
	    inst = inst._reactInternals;
	    var lane = requestUpdateLane(),
	      update = createUpdate(lane);
	    update.tag = 2;
	    void 0 !== callback && null !== callback && (update.callback = callback);
	    callback = enqueueUpdate(inst, update, lane);
	    null !== callback &&
	      (scheduleUpdateOnFiber(callback, inst, lane),
	      entangleTransitions(callback, inst, lane));
	  }
	};
	function checkShouldComponentUpdate(
	  workInProgress,
	  ctor,
	  oldProps,
	  newProps,
	  oldState,
	  newState,
	  nextContext
	) {
	  workInProgress = workInProgress.stateNode;
	  return "function" === typeof workInProgress.shouldComponentUpdate
	    ? workInProgress.shouldComponentUpdate(newProps, newState, nextContext)
	    : ctor.prototype && ctor.prototype.isPureReactComponent
	      ? !shallowEqual(oldProps, newProps) || !shallowEqual(oldState, newState)
	      : true;
	}
	function callComponentWillReceiveProps(
	  workInProgress,
	  instance,
	  newProps,
	  nextContext
	) {
	  workInProgress = instance.state;
	  "function" === typeof instance.componentWillReceiveProps &&
	    instance.componentWillReceiveProps(newProps, nextContext);
	  "function" === typeof instance.UNSAFE_componentWillReceiveProps &&
	    instance.UNSAFE_componentWillReceiveProps(newProps, nextContext);
	  instance.state !== workInProgress &&
	    classComponentUpdater.enqueueReplaceState(instance, instance.state, null);
	}
	function resolveClassComponentProps(Component, baseProps) {
	  var newProps = baseProps;
	  if ("ref" in baseProps) {
	    newProps = {};
	    for (var propName in baseProps)
	      "ref" !== propName && (newProps[propName] = baseProps[propName]);
	  }
	  if ((Component = Component.defaultProps)) {
	    newProps === baseProps && (newProps = assign({}, newProps));
	    for (var propName$77 in Component)
	      void 0 === newProps[propName$77] &&
	        (newProps[propName$77] = Component[propName$77]);
	  }
	  return newProps;
	}
	function defaultOnUncaughtError(error) {
	  reportGlobalError(error);
	}
	function defaultOnCaughtError(error) {
	  console.error(error);
	}
	function defaultOnRecoverableError(error) {
	  reportGlobalError(error);
	}
	function logUncaughtError(root, errorInfo) {
	  try {
	    var onUncaughtError = root.onUncaughtError;
	    onUncaughtError(errorInfo.value, { componentStack: errorInfo.stack });
	  } catch (e$78) {
	    setTimeout(function () {
	      throw e$78;
	    });
	  }
	}
	function logCaughtError(root, boundary, errorInfo) {
	  try {
	    var onCaughtError = root.onCaughtError;
	    onCaughtError(errorInfo.value, {
	      componentStack: errorInfo.stack,
	      errorBoundary: 1 === boundary.tag ? boundary.stateNode : null
	    });
	  } catch (e$79) {
	    setTimeout(function () {
	      throw e$79;
	    });
	  }
	}
	function createRootErrorUpdate(root, errorInfo, lane) {
	  lane = createUpdate(lane);
	  lane.tag = 3;
	  lane.payload = { element: null };
	  lane.callback = function () {
	    logUncaughtError(root, errorInfo);
	  };
	  return lane;
	}
	function createClassErrorUpdate(lane) {
	  lane = createUpdate(lane);
	  lane.tag = 3;
	  return lane;
	}
	function initializeClassErrorUpdate(update, root, fiber, errorInfo) {
	  var getDerivedStateFromError = fiber.type.getDerivedStateFromError;
	  if ("function" === typeof getDerivedStateFromError) {
	    var error = errorInfo.value;
	    update.payload = function () {
	      return getDerivedStateFromError(error);
	    };
	    update.callback = function () {
	      logCaughtError(root, fiber, errorInfo);
	    };
	  }
	  var inst = fiber.stateNode;
	  null !== inst &&
	    "function" === typeof inst.componentDidCatch &&
	    (update.callback = function () {
	      logCaughtError(root, fiber, errorInfo);
	      "function" !== typeof getDerivedStateFromError &&
	        (null === legacyErrorBoundariesThatAlreadyFailed
	          ? (legacyErrorBoundariesThatAlreadyFailed = new Set([this]))
	          : legacyErrorBoundariesThatAlreadyFailed.add(this));
	      var stack = errorInfo.stack;
	      this.componentDidCatch(errorInfo.value, {
	        componentStack: null !== stack ? stack : ""
	      });
	    });
	}
	function throwException(
	  root,
	  returnFiber,
	  sourceFiber,
	  value,
	  rootRenderLanes
	) {
	  sourceFiber.flags |= 32768;
	  if (
	    null !== value &&
	    "object" === typeof value &&
	    "function" === typeof value.then
	  ) {
	    returnFiber = sourceFiber.alternate;
	    null !== returnFiber &&
	      propagateParentContextChanges(
	        returnFiber,
	        sourceFiber,
	        rootRenderLanes,
	        true
	      );
	    sourceFiber = suspenseHandlerStackCursor.current;
	    if (null !== sourceFiber) {
	      switch (sourceFiber.tag) {
	        case 31:
	        case 13:
	        case 19:
	          return (
	            null === shellBoundary
	              ? renderDidSuspendDelayIfPossible()
	              : null === sourceFiber.alternate &&
	                0 === workInProgressRootExitStatus &&
	                (workInProgressRootExitStatus = 3),
	            (sourceFiber.flags &= -257),
	            (sourceFiber.flags |= 65536),
	            (sourceFiber.lanes = rootRenderLanes),
	            value === noopSuspenseyCommitThenable
	              ? (sourceFiber.flags |= 16384)
	              : ((returnFiber = sourceFiber.updateQueue),
	                null === returnFiber
	                  ? (sourceFiber.updateQueue = new Set([value]))
	                  : returnFiber.add(value),
	                attachPingListener(root, value, rootRenderLanes)),
	            false
	          );
	        case 22:
	          return (
	            (sourceFiber.flags |= 65536),
	            value === noopSuspenseyCommitThenable
	              ? (sourceFiber.flags |= 16384)
	              : ((returnFiber = sourceFiber.updateQueue),
	                null === returnFiber
	                  ? ((returnFiber = {
	                      transitions: null,
	                      markerInstances: null,
	                      retryQueue: new Set([value])
	                    }),
	                    (sourceFiber.updateQueue = returnFiber))
	                  : ((sourceFiber = returnFiber.retryQueue),
	                    null === sourceFiber
	                      ? (returnFiber.retryQueue = new Set([value]))
	                      : sourceFiber.add(value)),
	                attachPingListener(root, value, rootRenderLanes)),
	            false
	          );
	      }
	      throw Error(formatProdErrorMessage(435, sourceFiber.tag));
	    }
	    attachPingListener(root, value, rootRenderLanes);
	    renderDidSuspendDelayIfPossible();
	    return false;
	  }
	  if (isHydrating)
	    return (
	      (returnFiber = suspenseHandlerStackCursor.current),
	      null !== returnFiber
	        ? (0 === (returnFiber.flags & 65536) && (returnFiber.flags |= 256),
	          (returnFiber.flags |= 65536),
	          (returnFiber.lanes = rootRenderLanes),
	          value !== HydrationMismatchException &&
	            ((root = Error(formatProdErrorMessage(422), { cause: value })),
	            queueHydrationError(createCapturedValueAtFiber(root, sourceFiber))))
	        : (value !== HydrationMismatchException &&
	            ((returnFiber = Error(formatProdErrorMessage(423), {
	              cause: value
	            })),
	            queueHydrationError(
	              createCapturedValueAtFiber(returnFiber, sourceFiber)
	            )),
	          (root = root.current.alternate),
	          (root.flags |= 65536),
	          (rootRenderLanes &= -rootRenderLanes),
	          (root.lanes |= rootRenderLanes),
	          (value = createCapturedValueAtFiber(value, sourceFiber)),
	          (rootRenderLanes = createRootErrorUpdate(
	            root.stateNode,
	            value,
	            rootRenderLanes
	          )),
	          enqueueCapturedUpdate(root, rootRenderLanes),
	          4 !== workInProgressRootExitStatus &&
	            (workInProgressRootExitStatus = 2)),
	      false
	    );
	  var wrapperError = Error(formatProdErrorMessage(520), { cause: value });
	  wrapperError = createCapturedValueAtFiber(wrapperError, sourceFiber);
	  null === workInProgressRootConcurrentErrors
	    ? (workInProgressRootConcurrentErrors = [wrapperError])
	    : workInProgressRootConcurrentErrors.push(wrapperError);
	  4 !== workInProgressRootExitStatus && (workInProgressRootExitStatus = 2);
	  if (null === returnFiber) return true;
	  value = createCapturedValueAtFiber(value, sourceFiber);
	  sourceFiber = returnFiber;
	  do {
	    switch (sourceFiber.tag) {
	      case 3:
	        return (
	          (sourceFiber.flags |= 65536),
	          (root = rootRenderLanes & -rootRenderLanes),
	          (sourceFiber.lanes |= root),
	          (root = createRootErrorUpdate(sourceFiber.stateNode, value, root)),
	          enqueueCapturedUpdate(sourceFiber, root),
	          false
	        );
	      case 1:
	        returnFiber = sourceFiber.type;
	        wrapperError = sourceFiber.stateNode;
	        if (
	          0 === (sourceFiber.flags & 128) &&
	          ("function" === typeof returnFiber.getDerivedStateFromError ||
	            (null !== wrapperError &&
	              "function" === typeof wrapperError.componentDidCatch &&
	              (null === legacyErrorBoundariesThatAlreadyFailed ||
	                !legacyErrorBoundariesThatAlreadyFailed.has(wrapperError))))
	        )
	          return (
	            (sourceFiber.flags |= 65536),
	            (rootRenderLanes &= -rootRenderLanes),
	            (sourceFiber.lanes |= rootRenderLanes),
	            (rootRenderLanes = createClassErrorUpdate(rootRenderLanes)),
	            initializeClassErrorUpdate(
	              rootRenderLanes,
	              root,
	              sourceFiber,
	              value
	            ),
	            enqueueCapturedUpdate(sourceFiber, rootRenderLanes),
	            false
	          );
	        break;
	      case 22:
	        if (null !== sourceFiber.memoizedState)
	          return (sourceFiber.flags |= 65536), false;
	    }
	    sourceFiber = sourceFiber.return;
	  } while (null !== sourceFiber);
	  return false;
	}
	var SelectiveHydrationException = Error(formatProdErrorMessage(461)),
	  didReceiveUpdate = false;
	function reconcileChildren(current, workInProgress, nextChildren, renderLanes) {
	  workInProgress.child =
	    null === current
	      ? mountChildFibers(workInProgress, null, nextChildren, renderLanes)
	      : reconcileChildFibers(
	          workInProgress,
	          current.child,
	          nextChildren,
	          renderLanes
	        );
	}
	function updateForwardRef(
	  current,
	  workInProgress,
	  Component,
	  nextProps,
	  renderLanes
	) {
	  Component = Component.render;
	  var ref = workInProgress.ref;
	  if ("ref" in nextProps) {
	    var propsWithoutRef = {};
	    for (var key in nextProps)
	      "ref" !== key && (propsWithoutRef[key] = nextProps[key]);
	  } else propsWithoutRef = nextProps;
	  prepareToReadContext(workInProgress);
	  nextProps = renderWithHooks(
	    current,
	    workInProgress,
	    Component,
	    propsWithoutRef,
	    ref,
	    renderLanes
	  );
	  key = checkDidRenderIdHook();
	  if (null !== current && !didReceiveUpdate)
	    return (
	      bailoutHooks(current, workInProgress, renderLanes),
	      bailoutOnAlreadyFinishedWork(current, workInProgress, renderLanes)
	    );
	  isHydrating && key && pushMaterializedTreeId(workInProgress);
	  workInProgress.flags |= 1;
	  reconcileChildren(current, workInProgress, nextProps, renderLanes);
	  return workInProgress.child;
	}
	function updateMemoComponent(
	  current,
	  workInProgress,
	  Component,
	  nextProps,
	  renderLanes
	) {
	  if (null === current) {
	    var type = Component.type;
	    if (
	      "function" === typeof type &&
	      !shouldConstruct(type) &&
	      void 0 === type.defaultProps &&
	      null === Component.compare
	    )
	      return (
	        (workInProgress.tag = 15),
	        (workInProgress.type = type),
	        updateSimpleMemoComponent(
	          current,
	          workInProgress,
	          type,
	          nextProps,
	          renderLanes
	        )
	      );
	    current = createFiberFromTypeAndProps(
	      Component.type,
	      null,
	      nextProps,
	      workInProgress,
	      workInProgress.mode,
	      renderLanes
	    );
	    current.ref = workInProgress.ref;
	    current.return = workInProgress;
	    return (workInProgress.child = current);
	  }
	  type = current.child;
	  if (!checkScheduledUpdateOrContext(current, renderLanes)) {
	    var prevProps = type.memoizedProps;
	    Component = Component.compare;
	    Component = null !== Component ? Component : shallowEqual;
	    if (Component(prevProps, nextProps) && current.ref === workInProgress.ref)
	      return bailoutOnAlreadyFinishedWork(current, workInProgress, renderLanes);
	  }
	  workInProgress.flags |= 1;
	  current = createWorkInProgress(type, nextProps);
	  current.ref = workInProgress.ref;
	  current.return = workInProgress;
	  return (workInProgress.child = current);
	}
	function updateSimpleMemoComponent(
	  current,
	  workInProgress,
	  Component,
	  nextProps,
	  renderLanes
	) {
	  if (null !== current) {
	    var prevProps = current.memoizedProps;
	    if (
	      shallowEqual(prevProps, nextProps) &&
	      current.ref === workInProgress.ref
	    )
	      if (
	        ((didReceiveUpdate = false),
	        (workInProgress.pendingProps = nextProps = prevProps),
	        checkScheduledUpdateOrContext(current, renderLanes))
	      )
	        0 !== (current.flags & 131072) && (didReceiveUpdate = true);
	      else
	        return (
	          (workInProgress.lanes = current.lanes),
	          bailoutOnAlreadyFinishedWork(current, workInProgress, renderLanes)
	        );
	  }
	  return updateFunctionComponent(
	    current,
	    workInProgress,
	    Component,
	    nextProps,
	    renderLanes
	  );
	}
	function updateOffscreenComponent(
	  current,
	  workInProgress,
	  renderLanes,
	  nextProps
	) {
	  var nextChildren = nextProps.children,
	    prevState = null !== current ? current.memoizedState : null;
	  null === current &&
	    null === workInProgress.stateNode &&
	    (workInProgress.stateNode = {
	      _visibility: 1,
	      _pendingMarkers: null,
	      _retryCache: null,
	      _transitions: null
	    });
	  if ("hidden" === nextProps.mode) {
	    if (0 !== (workInProgress.flags & 128)) {
	      prevState =
	        null !== prevState ? prevState.baseLanes | renderLanes : renderLanes;
	      if (null !== current) {
	        nextProps = workInProgress.child = current.child;
	        for (nextChildren = 0; null !== nextProps; )
	          (nextChildren =
	            nextChildren | nextProps.lanes | nextProps.childLanes),
	            (nextProps = nextProps.sibling);
	        nextProps = nextChildren & ~prevState;
	      } else (nextProps = 0), (workInProgress.child = null);
	      return deferHiddenOffscreenComponent(
	        current,
	        workInProgress,
	        prevState,
	        renderLanes,
	        nextProps
	      );
	    }
	    if (0 !== (renderLanes & 536870912))
	      (workInProgress.memoizedState = { baseLanes: 0, cachePool: null }),
	        null !== current &&
	          pushTransition(
	            workInProgress,
	            null !== prevState ? prevState.cachePool : null
	          ),
	        null !== prevState
	          ? pushHiddenContext(workInProgress, prevState)
	          : reuseHiddenContextOnStack(),
	        pushOffscreenSuspenseHandler(workInProgress);
	    else
	      return (
	        (nextProps = workInProgress.lanes = 536870912),
	        deferHiddenOffscreenComponent(
	          current,
	          workInProgress,
	          null !== prevState ? prevState.baseLanes | renderLanes : renderLanes,
	          renderLanes,
	          nextProps
	        )
	      );
	  } else
	    null !== prevState
	      ? (pushTransition(workInProgress, prevState.cachePool),
	        pushHiddenContext(workInProgress, prevState),
	        reuseSuspenseHandlerOnStack(),
	        (workInProgress.memoizedState = null))
	      : (null !== current && pushTransition(workInProgress, null),
	        reuseHiddenContextOnStack(),
	        reuseSuspenseHandlerOnStack());
	  reconcileChildren(current, workInProgress, nextChildren, renderLanes);
	  return workInProgress.child;
	}
	function bailoutOffscreenComponent(current, workInProgress) {
	  (null !== current && 22 === current.tag) ||
	    null !== workInProgress.stateNode ||
	    (workInProgress.stateNode = {
	      _visibility: 1,
	      _pendingMarkers: null,
	      _retryCache: null,
	      _transitions: null
	    });
	  return workInProgress.sibling;
	}
	function deferHiddenOffscreenComponent(
	  current,
	  workInProgress,
	  nextBaseLanes,
	  renderLanes,
	  remainingChildLanes
	) {
	  var JSCompiler_inline_result = peekCacheFromPool();
	  JSCompiler_inline_result =
	    null === JSCompiler_inline_result
	      ? null
	      : { parent: CacheContext._currentValue, pool: JSCompiler_inline_result };
	  workInProgress.memoizedState = {
	    baseLanes: nextBaseLanes,
	    cachePool: JSCompiler_inline_result
	  };
	  null !== current && pushTransition(workInProgress, null);
	  reuseHiddenContextOnStack();
	  pushOffscreenSuspenseHandler(workInProgress);
	  null !== current &&
	    propagateParentContextChanges(current, workInProgress, renderLanes, true);
	  workInProgress.childLanes = remainingChildLanes;
	  return null;
	}
	function mountActivityChildren(workInProgress, nextProps) {
	  nextProps = mountWorkInProgressOffscreenFiber(
	    { mode: nextProps.mode, children: nextProps.children },
	    workInProgress.mode
	  );
	  nextProps.ref = workInProgress.ref;
	  workInProgress.child = nextProps;
	  nextProps.return = workInProgress;
	  return nextProps;
	}
	function retryActivityComponentWithoutHydrating(
	  current,
	  workInProgress,
	  renderLanes
	) {
	  reconcileChildFibers(workInProgress, current.child, null, renderLanes);
	  current = mountActivityChildren(workInProgress, workInProgress.pendingProps);
	  current.flags |= 2;
	  popSuspenseHandler(workInProgress);
	  workInProgress.memoizedState = null;
	  return current;
	}
	function updateActivityComponent(current, workInProgress, renderLanes) {
	  var nextProps = workInProgress.pendingProps,
	    didSuspend = 0 !== (workInProgress.flags & 128);
	  workInProgress.flags &= -129;
	  if (null === current) {
	    if (isHydrating) {
	      if ("hidden" === nextProps.mode)
	        return (
	          (current = mountActivityChildren(workInProgress, nextProps)),
	          (workInProgress.lanes = 536870912),
	          (current.memoizedState = { baseLanes: 0, cachePool: null }),
	          bailoutOffscreenComponent(null, current)
	        );
	      pushDehydratedActivitySuspenseHandler(workInProgress);
	      (current = nextHydratableInstance)
	        ? ((current = canHydrateHydrationBoundary(
	            current,
	            rootOrSingletonContext
	          )),
	          (current = null !== current && "&" === current.data ? current : null),
	          null !== current &&
	            ((workInProgress.memoizedState = {
	              dehydrated: current,
	              treeContext:
	                null !== treeContextProvider
	                  ? { id: treeContextId, overflow: treeContextOverflow }
	                  : null,
	              retryLane: 536870912,
	              hydrationErrors: null
	            }),
	            (renderLanes = createFiberFromDehydratedFragment(current)),
	            (renderLanes.return = workInProgress),
	            (workInProgress.child = renderLanes),
	            (hydrationParentFiber = workInProgress),
	            (nextHydratableInstance = null)))
	        : (current = null);
	      if (null === current) throw throwOnHydrationMismatch(workInProgress);
	      workInProgress.lanes = 536870912;
	      return null;
	    }
	    return mountActivityChildren(workInProgress, nextProps);
	  }
	  var prevState = current.memoizedState;
	  if (null !== prevState) {
	    var dehydrated = prevState.dehydrated;
	    pushDehydratedActivitySuspenseHandler(workInProgress);
	    if (didSuspend)
	      if (workInProgress.flags & 256)
	        (workInProgress.flags &= -257),
	          (workInProgress = retryActivityComponentWithoutHydrating(
	            current,
	            workInProgress,
	            renderLanes
	          ));
	      else if (null !== workInProgress.memoizedState)
	        (workInProgress.child = current.child),
	          (workInProgress.flags |= 128),
	          (workInProgress = null);
	      else throw Error(formatProdErrorMessage(558));
	    else if (
	      (didReceiveUpdate ||
	        propagateParentContextChanges(current, workInProgress, renderLanes, false),
	      (didSuspend = 0 !== (renderLanes & current.childLanes)),
	      didReceiveUpdate || didSuspend)
	    ) {
	      if (null === currentTreeHiddenStackCursor.current) {
	        nextProps = workInProgressRoot;
	        if (
	          null !== nextProps &&
	          ((dehydrated = getBumpedLaneForHydration(nextProps, renderLanes)),
	          0 !== dehydrated && dehydrated !== prevState.retryLane)
	        )
	          throw (
	            ((prevState.retryLane = dehydrated),
	            enqueueConcurrentRenderForLane(current, dehydrated),
	            scheduleUpdateOnFiber(nextProps, current, dehydrated),
	            SelectiveHydrationException)
	          );
	        renderDidSuspendDelayIfPossible();
	      }
	      workInProgress = retryActivityComponentWithoutHydrating(
	        current,
	        workInProgress,
	        renderLanes
	      );
	    } else
	      (current = prevState.treeContext),
	        (nextHydratableInstance = getNextHydratable(dehydrated.nextSibling)),
	        (hydrationParentFiber = workInProgress),
	        (isHydrating = true),
	        (hydrationErrors = null),
	        (rootOrSingletonContext = false),
	        null !== current &&
	          restoreSuspendedTreeContext(workInProgress, current),
	        (workInProgress = mountActivityChildren(workInProgress, nextProps)),
	        (workInProgress.flags |= 134221824);
	    return workInProgress;
	  }
	  current = createWorkInProgress(current.child, {
	    mode: nextProps.mode,
	    children: nextProps.children
	  });
	  current.ref = workInProgress.ref;
	  workInProgress.child = current;
	  current.return = workInProgress;
	  return current;
	}
	function markRef(current, workInProgress) {
	  var ref = workInProgress.ref;
	  if (null === ref)
	    null !== current &&
	      null !== current.ref &&
	      (workInProgress.flags |= 4194816);
	  else {
	    if ("function" !== typeof ref && "object" !== typeof ref)
	      throw Error(formatProdErrorMessage(284));
	    if (null === current || current.ref !== ref)
	      workInProgress.flags |= 4194816;
	  }
	}
	function updateFunctionComponent(
	  current,
	  workInProgress,
	  Component,
	  nextProps,
	  renderLanes
	) {
	  prepareToReadContext(workInProgress);
	  Component = renderWithHooks(
	    current,
	    workInProgress,
	    Component,
	    nextProps,
	    void 0,
	    renderLanes
	  );
	  nextProps = checkDidRenderIdHook();
	  if (null !== current && !didReceiveUpdate)
	    return (
	      bailoutHooks(current, workInProgress, renderLanes),
	      bailoutOnAlreadyFinishedWork(current, workInProgress, renderLanes)
	    );
	  isHydrating && nextProps && pushMaterializedTreeId(workInProgress);
	  workInProgress.flags |= 1;
	  reconcileChildren(current, workInProgress, Component, renderLanes);
	  return workInProgress.child;
	}
	function replayFunctionComponent(
	  current,
	  workInProgress,
	  nextProps,
	  Component,
	  secondArg,
	  renderLanes
	) {
	  prepareToReadContext(workInProgress);
	  workInProgress.updateQueue = null;
	  nextProps = renderWithHooksAgain(
	    workInProgress,
	    Component,
	    nextProps,
	    secondArg
	  );
	  finishRenderingHooks(current);
	  Component = checkDidRenderIdHook();
	  if (null !== current && !didReceiveUpdate)
	    return (
	      bailoutHooks(current, workInProgress, renderLanes),
	      bailoutOnAlreadyFinishedWork(current, workInProgress, renderLanes)
	    );
	  isHydrating && Component && pushMaterializedTreeId(workInProgress);
	  workInProgress.flags |= 1;
	  reconcileChildren(current, workInProgress, nextProps, renderLanes);
	  return workInProgress.child;
	}
	function updateClassComponent(
	  current,
	  workInProgress,
	  Component,
	  nextProps,
	  renderLanes
	) {
	  prepareToReadContext(workInProgress);
	  if (null === workInProgress.stateNode) {
	    var context = emptyContextObject,
	      contextType = Component.contextType;
	    "object" === typeof contextType &&
	      null !== contextType &&
	      (context = readContext(contextType));
	    context = new Component(nextProps, context);
	    workInProgress.memoizedState =
	      null !== context.state && void 0 !== context.state ? context.state : null;
	    context.updater = classComponentUpdater;
	    workInProgress.stateNode = context;
	    context._reactInternals = workInProgress;
	    context = workInProgress.stateNode;
	    context.props = nextProps;
	    context.state = workInProgress.memoizedState;
	    context.refs = {};
	    initializeUpdateQueue(workInProgress);
	    contextType = Component.contextType;
	    context.context =
	      "object" === typeof contextType && null !== contextType
	        ? readContext(contextType)
	        : emptyContextObject;
	    context.state = workInProgress.memoizedState;
	    contextType = Component.getDerivedStateFromProps;
	    "function" === typeof contextType &&
	      (applyDerivedStateFromProps(
	        workInProgress,
	        Component,
	        contextType,
	        nextProps
	      ),
	      (context.state = workInProgress.memoizedState));
	    "function" === typeof Component.getDerivedStateFromProps ||
	      "function" === typeof context.getSnapshotBeforeUpdate ||
	      ("function" !== typeof context.UNSAFE_componentWillMount &&
	        "function" !== typeof context.componentWillMount) ||
	      ((contextType = context.state),
	      "function" === typeof context.componentWillMount &&
	        context.componentWillMount(),
	      "function" === typeof context.UNSAFE_componentWillMount &&
	        context.UNSAFE_componentWillMount(),
	      contextType !== context.state &&
	        classComponentUpdater.enqueueReplaceState(context, context.state, null),
	      processUpdateQueue(workInProgress, nextProps, context, renderLanes),
	      suspendIfUpdateReadFromEntangledAsyncAction(),
	      (context.state = workInProgress.memoizedState));
	    "function" === typeof context.componentDidMount &&
	      (workInProgress.flags |= 4194308);
	    nextProps = true;
	  } else if (null === current) {
	    context = workInProgress.stateNode;
	    var unresolvedOldProps = workInProgress.memoizedProps,
	      oldProps = resolveClassComponentProps(Component, unresolvedOldProps);
	    context.props = oldProps;
	    var oldContext = context.context,
	      contextType$jscomp$0 = Component.contextType;
	    contextType = emptyContextObject;
	    "object" === typeof contextType$jscomp$0 &&
	      null !== contextType$jscomp$0 &&
	      (contextType = readContext(contextType$jscomp$0));
	    var getDerivedStateFromProps = Component.getDerivedStateFromProps;
	    contextType$jscomp$0 =
	      "function" === typeof getDerivedStateFromProps ||
	      "function" === typeof context.getSnapshotBeforeUpdate;
	    unresolvedOldProps = workInProgress.pendingProps !== unresolvedOldProps;
	    contextType$jscomp$0 ||
	      ("function" !== typeof context.UNSAFE_componentWillReceiveProps &&
	        "function" !== typeof context.componentWillReceiveProps) ||
	      ((unresolvedOldProps || oldContext !== contextType) &&
	        callComponentWillReceiveProps(
	          workInProgress,
	          context,
	          nextProps,
	          contextType
	        ));
	    hasForceUpdate = false;
	    var oldState = workInProgress.memoizedState;
	    context.state = oldState;
	    processUpdateQueue(workInProgress, nextProps, context, renderLanes);
	    suspendIfUpdateReadFromEntangledAsyncAction();
	    oldContext = workInProgress.memoizedState;
	    unresolvedOldProps || oldState !== oldContext || hasForceUpdate
	      ? ("function" === typeof getDerivedStateFromProps &&
	          (applyDerivedStateFromProps(
	            workInProgress,
	            Component,
	            getDerivedStateFromProps,
	            nextProps
	          ),
	          (oldContext = workInProgress.memoizedState)),
	        (oldProps =
	          hasForceUpdate ||
	          checkShouldComponentUpdate(
	            workInProgress,
	            Component,
	            oldProps,
	            nextProps,
	            oldState,
	            oldContext,
	            contextType
	          ))
	          ? (contextType$jscomp$0 ||
	              ("function" !== typeof context.UNSAFE_componentWillMount &&
	                "function" !== typeof context.componentWillMount) ||
	              ("function" === typeof context.componentWillMount &&
	                context.componentWillMount(),
	              "function" === typeof context.UNSAFE_componentWillMount &&
	                context.UNSAFE_componentWillMount()),
	            "function" === typeof context.componentDidMount &&
	              (workInProgress.flags |= 4194308))
	          : ("function" === typeof context.componentDidMount &&
	              (workInProgress.flags |= 4194308),
	            (workInProgress.memoizedProps = nextProps),
	            (workInProgress.memoizedState = oldContext)),
	        (context.props = nextProps),
	        (context.state = oldContext),
	        (context.context = contextType),
	        (nextProps = oldProps))
	      : ("function" === typeof context.componentDidMount &&
	          (workInProgress.flags |= 4194308),
	        (nextProps = false));
	  } else {
	    context = workInProgress.stateNode;
	    cloneUpdateQueue(current, workInProgress);
	    contextType = workInProgress.memoizedProps;
	    contextType$jscomp$0 = resolveClassComponentProps(Component, contextType);
	    context.props = contextType$jscomp$0;
	    getDerivedStateFromProps = workInProgress.pendingProps;
	    oldState = context.context;
	    oldContext = Component.contextType;
	    oldProps = emptyContextObject;
	    "object" === typeof oldContext &&
	      null !== oldContext &&
	      (oldProps = readContext(oldContext));
	    unresolvedOldProps = Component.getDerivedStateFromProps;
	    (oldContext =
	      "function" === typeof unresolvedOldProps ||
	      "function" === typeof context.getSnapshotBeforeUpdate) ||
	      ("function" !== typeof context.UNSAFE_componentWillReceiveProps &&
	        "function" !== typeof context.componentWillReceiveProps) ||
	      ((contextType !== getDerivedStateFromProps || oldState !== oldProps) &&
	        callComponentWillReceiveProps(
	          workInProgress,
	          context,
	          nextProps,
	          oldProps
	        ));
	    hasForceUpdate = false;
	    oldState = workInProgress.memoizedState;
	    context.state = oldState;
	    processUpdateQueue(workInProgress, nextProps, context, renderLanes);
	    suspendIfUpdateReadFromEntangledAsyncAction();
	    var newState = workInProgress.memoizedState;
	    contextType !== getDerivedStateFromProps ||
	    oldState !== newState ||
	    hasForceUpdate ||
	    (null !== current &&
	      null !== current.dependencies &&
	      checkIfContextChanged(current.dependencies))
	      ? ("function" === typeof unresolvedOldProps &&
	          (applyDerivedStateFromProps(
	            workInProgress,
	            Component,
	            unresolvedOldProps,
	            nextProps
	          ),
	          (newState = workInProgress.memoizedState)),
	        (contextType$jscomp$0 =
	          hasForceUpdate ||
	          checkShouldComponentUpdate(
	            workInProgress,
	            Component,
	            contextType$jscomp$0,
	            nextProps,
	            oldState,
	            newState,
	            oldProps
	          ) ||
	          (null !== current &&
	            null !== current.dependencies &&
	            checkIfContextChanged(current.dependencies)))
	          ? (oldContext ||
	              ("function" !== typeof context.UNSAFE_componentWillUpdate &&
	                "function" !== typeof context.componentWillUpdate) ||
	              ("function" === typeof context.componentWillUpdate &&
	                context.componentWillUpdate(nextProps, newState, oldProps),
	              "function" === typeof context.UNSAFE_componentWillUpdate &&
	                context.UNSAFE_componentWillUpdate(
	                  nextProps,
	                  newState,
	                  oldProps
	                )),
	            "function" === typeof context.componentDidUpdate &&
	              (workInProgress.flags |= 4),
	            "function" === typeof context.getSnapshotBeforeUpdate &&
	              (workInProgress.flags |= 1024))
	          : ("function" !== typeof context.componentDidUpdate ||
	              (contextType === current.memoizedProps &&
	                oldState === current.memoizedState) ||
	              (workInProgress.flags |= 4),
	            "function" !== typeof context.getSnapshotBeforeUpdate ||
	              (contextType === current.memoizedProps &&
	                oldState === current.memoizedState) ||
	              (workInProgress.flags |= 1024),
	            (workInProgress.memoizedProps = nextProps),
	            (workInProgress.memoizedState = newState)),
	        (context.props = nextProps),
	        (context.state = newState),
	        (context.context = oldProps),
	        (nextProps = contextType$jscomp$0))
	      : ("function" !== typeof context.componentDidUpdate ||
	          (contextType === current.memoizedProps &&
	            oldState === current.memoizedState) ||
	          (workInProgress.flags |= 4),
	        "function" !== typeof context.getSnapshotBeforeUpdate ||
	          (contextType === current.memoizedProps &&
	            oldState === current.memoizedState) ||
	          (workInProgress.flags |= 1024),
	        (nextProps = false));
	  }
	  context = nextProps;
	  markRef(current, workInProgress);
	  nextProps = 0 !== (workInProgress.flags & 128);
	  context || nextProps
	    ? ((context = workInProgress.stateNode),
	      (Component =
	        nextProps && "function" !== typeof Component.getDerivedStateFromError
	          ? null
	          : context.render()),
	      (workInProgress.flags |= 1),
	      null !== current && nextProps
	        ? ((workInProgress.child = reconcileChildFibers(
	            workInProgress,
	            current.child,
	            null,
	            renderLanes
	          )),
	          (workInProgress.child = reconcileChildFibers(
	            workInProgress,
	            null,
	            Component,
	            renderLanes
	          )))
	        : reconcileChildren(current, workInProgress, Component, renderLanes),
	      (workInProgress.memoizedState = context.state),
	      (current = workInProgress.child))
	    : (current = bailoutOnAlreadyFinishedWork(
	        current,
	        workInProgress,
	        renderLanes
	      ));
	  return current;
	}
	function mountHostRootWithoutHydrating(
	  current,
	  workInProgress,
	  nextChildren,
	  renderLanes
	) {
	  resetHydrationState();
	  workInProgress.flags |= 256;
	  reconcileChildren(current, workInProgress, nextChildren, renderLanes);
	  return workInProgress.child;
	}
	var SUSPENDED_MARKER = {
	  dehydrated: null,
	  treeContext: null,
	  retryLane: 0,
	  hydrationErrors: null
	};
	function mountSuspenseOffscreenState(renderLanes) {
	  return { baseLanes: renderLanes, cachePool: getSuspendedCache() };
	}
	function getRemainingWorkInPrimaryTree(
	  current,
	  primaryTreeDidDefer,
	  renderLanes
	) {
	  current = null !== current ? current.childLanes & ~renderLanes : 0;
	  primaryTreeDidDefer && (current |= workInProgressDeferredLane);
	  return current;
	}
	function updateSuspenseComponent(current, workInProgress, renderLanes) {
	  var nextProps = workInProgress.pendingProps,
	    showFallback = false,
	    didSuspend = 0 !== (workInProgress.flags & 128),
	    JSCompiler_temp;
	  (JSCompiler_temp = didSuspend) ||
	    (JSCompiler_temp =
	      null !== current && null === current.memoizedState
	        ? false
	        : 0 !== (suspenseStackCursor.current & 2));
	  JSCompiler_temp && ((showFallback = true), (workInProgress.flags &= -129));
	  JSCompiler_temp = 0 !== (workInProgress.flags & 32);
	  workInProgress.flags &= -33;
	  if (null === current) {
	    if (isHydrating) {
	      showFallback
	        ? pushPrimaryTreeSuspenseHandler(workInProgress)
	        : reuseSuspenseHandlerOnStack();
	      (current = nextHydratableInstance)
	        ? ((current = canHydrateHydrationBoundary(
	            current,
	            rootOrSingletonContext
	          )),
	          (current = null !== current && "&" !== current.data ? current : null),
	          null !== current &&
	            ((workInProgress.memoizedState = {
	              dehydrated: current,
	              treeContext:
	                null !== treeContextProvider
	                  ? { id: treeContextId, overflow: treeContextOverflow }
	                  : null,
	              retryLane: 536870912,
	              hydrationErrors: null
	            }),
	            (renderLanes = createFiberFromDehydratedFragment(current)),
	            (renderLanes.return = workInProgress),
	            (workInProgress.child = renderLanes),
	            (hydrationParentFiber = workInProgress),
	            (nextHydratableInstance = null)))
	        : (current = null);
	      if (null === current) throw throwOnHydrationMismatch(workInProgress);
	      isSuspenseInstanceFallback(current)
	        ? (workInProgress.lanes = 32)
	        : (workInProgress.lanes = 536870912);
	      return null;
	    }
	    didSuspend = nextProps.children;
	    nextProps = nextProps.fallback;
	    if (showFallback)
	      return (
	        reuseSuspenseHandlerOnStack(),
	        (showFallback = workInProgress.mode),
	        (didSuspend = mountWorkInProgressOffscreenFiber(
	          { mode: "hidden", children: didSuspend },
	          showFallback
	        )),
	        (nextProps = createFiberFromFragment(
	          nextProps,
	          showFallback,
	          renderLanes,
	          null
	        )),
	        (didSuspend.return = workInProgress),
	        (nextProps.return = workInProgress),
	        (didSuspend.sibling = nextProps),
	        (workInProgress.child = didSuspend),
	        (nextProps = workInProgress.child),
	        (nextProps.memoizedState = mountSuspenseOffscreenState(renderLanes)),
	        (nextProps.childLanes = getRemainingWorkInPrimaryTree(
	          current,
	          JSCompiler_temp,
	          renderLanes
	        )),
	        (workInProgress.memoizedState = SUSPENDED_MARKER),
	        bailoutOffscreenComponent(null, nextProps)
	      );
	    pushPrimaryTreeSuspenseHandler(workInProgress);
	    return mountSuspensePrimaryChildren(workInProgress, didSuspend);
	  }
	  var prevState = current.memoizedState;
	  if (null !== prevState) {
	    var dehydrated$96 = prevState.dehydrated;
	    if (null !== dehydrated$96)
	      return updateDehydratedSuspenseComponent(
	        current,
	        workInProgress,
	        didSuspend,
	        JSCompiler_temp,
	        nextProps,
	        dehydrated$96,
	        prevState,
	        renderLanes
	      );
	  }
	  if (showFallback)
	    return (
	      reuseSuspenseHandlerOnStack(),
	      (showFallback = nextProps.fallback),
	      (didSuspend = workInProgress.mode),
	      (prevState = current.child),
	      (dehydrated$96 = prevState.sibling),
	      (nextProps = createWorkInProgress(prevState, {
	        mode: "hidden",
	        children: nextProps.children
	      })),
	      (nextProps.subtreeFlags = prevState.subtreeFlags & 1206910976),
	      null !== dehydrated$96
	        ? (showFallback = createWorkInProgress(dehydrated$96, showFallback))
	        : ((showFallback = createFiberFromFragment(
	            showFallback,
	            didSuspend,
	            renderLanes,
	            null
	          )),
	          (showFallback.flags |= 2)),
	      (showFallback.return = workInProgress),
	      (nextProps.return = workInProgress),
	      (nextProps.sibling = showFallback),
	      (workInProgress.child = nextProps),
	      bailoutOffscreenComponent(null, nextProps),
	      (nextProps = workInProgress.child),
	      (showFallback = current.child.memoizedState),
	      null === showFallback
	        ? (showFallback = mountSuspenseOffscreenState(renderLanes))
	        : ((didSuspend = showFallback.cachePool),
	          null !== didSuspend
	            ? ((prevState = CacheContext._currentValue),
	              (didSuspend =
	                didSuspend.parent !== prevState
	                  ? { parent: prevState, pool: prevState }
	                  : didSuspend))
	            : (didSuspend = getSuspendedCache()),
	          (showFallback = {
	            baseLanes: showFallback.baseLanes | renderLanes,
	            cachePool: didSuspend
	          })),
	      (nextProps.memoizedState = showFallback),
	      (nextProps.childLanes = getRemainingWorkInPrimaryTree(
	        current,
	        JSCompiler_temp,
	        renderLanes
	      )),
	      (workInProgress.memoizedState = SUSPENDED_MARKER),
	      bailoutOffscreenComponent(current.child, nextProps)
	    );
	  pushPrimaryTreeSuspenseHandler(workInProgress);
	  renderLanes = current.child;
	  current = renderLanes.sibling;
	  renderLanes = createWorkInProgress(renderLanes, {
	    mode: "visible",
	    children: nextProps.children
	  });
	  renderLanes.return = workInProgress;
	  renderLanes.sibling = null;
	  null !== current &&
	    ((JSCompiler_temp = workInProgress.deletions),
	    null === JSCompiler_temp
	      ? ((workInProgress.deletions = [current]), (workInProgress.flags |= 16))
	      : JSCompiler_temp.push(current));
	  workInProgress.child = renderLanes;
	  workInProgress.memoizedState = null;
	  return renderLanes;
	}
	function mountSuspensePrimaryChildren(workInProgress, primaryChildren) {
	  primaryChildren = mountWorkInProgressOffscreenFiber(
	    { mode: "visible", children: primaryChildren },
	    workInProgress.mode
	  );
	  primaryChildren.return = workInProgress;
	  return (workInProgress.child = primaryChildren);
	}
	function mountWorkInProgressOffscreenFiber(offscreenProps, mode) {
	  offscreenProps = createFiberImplClass(22, offscreenProps, null, mode);
	  offscreenProps.lanes = 0;
	  return offscreenProps;
	}
	function retrySuspenseComponentWithoutHydrating(
	  current,
	  workInProgress,
	  renderLanes
	) {
	  reconcileChildFibers(workInProgress, current.child, null, renderLanes);
	  current = mountSuspensePrimaryChildren(
	    workInProgress,
	    workInProgress.pendingProps.children
	  );
	  current.flags |= 2;
	  workInProgress.memoizedState = null;
	  return current;
	}
	function updateDehydratedSuspenseComponent(
	  current,
	  workInProgress,
	  didSuspend,
	  didPrimaryChildrenDefer,
	  nextProps,
	  suspenseInstance,
	  suspenseState,
	  renderLanes
	) {
	  if (didSuspend) {
	    if (workInProgress.flags & 256)
	      return (
	        pushPrimaryTreeSuspenseHandler(workInProgress),
	        (workInProgress.flags &= -257),
	        retrySuspenseComponentWithoutHydrating(
	          current,
	          workInProgress,
	          renderLanes
	        )
	      );
	    if (null !== workInProgress.memoizedState)
	      return (
	        reuseSuspenseHandlerOnStack(),
	        (workInProgress.child = current.child),
	        (workInProgress.flags |= 128),
	        null
	      );
	    reuseSuspenseHandlerOnStack();
	    suspenseInstance = nextProps.fallback;
	    suspenseState = workInProgress.mode;
	    nextProps = mountWorkInProgressOffscreenFiber(
	      { mode: "visible", children: nextProps.children },
	      suspenseState
	    );
	    suspenseInstance = createFiberFromFragment(
	      suspenseInstance,
	      suspenseState,
	      renderLanes,
	      null
	    );
	    suspenseInstance.flags |= 2;
	    nextProps.return = workInProgress;
	    suspenseInstance.return = workInProgress;
	    nextProps.sibling = suspenseInstance;
	    workInProgress.child = nextProps;
	    reconcileChildFibers(workInProgress, current.child, null, renderLanes);
	    nextProps = workInProgress.child;
	    nextProps.memoizedState = mountSuspenseOffscreenState(renderLanes);
	    nextProps.childLanes = getRemainingWorkInPrimaryTree(
	      current,
	      didPrimaryChildrenDefer,
	      renderLanes
	    );
	    workInProgress.memoizedState = SUSPENDED_MARKER;
	    return bailoutOffscreenComponent(null, nextProps);
	  }
	  pushPrimaryTreeSuspenseHandler(workInProgress);
	  if (isSuspenseInstanceFallback(suspenseInstance)) {
	    didPrimaryChildrenDefer =
	      suspenseInstance.nextSibling && suspenseInstance.nextSibling.dataset;
	    if (didPrimaryChildrenDefer) var digest = didPrimaryChildrenDefer.dgst;
	    didPrimaryChildrenDefer = digest;
	    "" !== didPrimaryChildrenDefer &&
	      ((nextProps = Error(formatProdErrorMessage(419))),
	      (nextProps.stack = ""),
	      (nextProps.digest = didPrimaryChildrenDefer),
	      queueHydrationError({ value: nextProps, source: null, stack: null }));
	    return retrySuspenseComponentWithoutHydrating(
	      current,
	      workInProgress,
	      renderLanes
	    );
	  }
	  didReceiveUpdate ||
	    propagateParentContextChanges(current, workInProgress, renderLanes, false);
	  didPrimaryChildrenDefer = 0 !== (renderLanes & current.childLanes);
	  if (didReceiveUpdate || didPrimaryChildrenDefer) {
	    if (null !== currentTreeHiddenStackCursor.current)
	      return retrySuspenseComponentWithoutHydrating(
	        current,
	        workInProgress,
	        renderLanes
	      );
	    didPrimaryChildrenDefer = workInProgressRoot;
	    if (
	      null !== didPrimaryChildrenDefer &&
	      ((nextProps = getBumpedLaneForHydration(
	        didPrimaryChildrenDefer,
	        renderLanes
	      )),
	      0 !== nextProps && nextProps !== suspenseState.retryLane)
	    )
	      throw (
	        ((suspenseState.retryLane = nextProps),
	        enqueueConcurrentRenderForLane(current, nextProps),
	        scheduleUpdateOnFiber(didPrimaryChildrenDefer, current, nextProps),
	        SelectiveHydrationException)
	      );
	    isSuspenseInstancePending(suspenseInstance) ||
	      renderDidSuspendDelayIfPossible();
	    return retrySuspenseComponentWithoutHydrating(
	      current,
	      workInProgress,
	      renderLanes
	    );
	  }
	  if (isSuspenseInstancePending(suspenseInstance))
	    return (
	      (workInProgress.flags |= 192),
	      (workInProgress.child = current.child),
	      null
	    );
	  current = suspenseState.treeContext;
	  nextHydratableInstance = getNextHydratable(suspenseInstance.nextSibling);
	  hydrationParentFiber = workInProgress;
	  isHydrating = true;
	  hydrationErrors = null;
	  rootOrSingletonContext = false;
	  null !== current && restoreSuspendedTreeContext(workInProgress, current);
	  workInProgress = mountSuspensePrimaryChildren(
	    workInProgress,
	    nextProps.children
	  );
	  workInProgress.flags |= 134221824;
	  return workInProgress;
	}
	function scheduleSuspenseWorkOnFiber(fiber, renderLanes, propagationRoot) {
	  fiber.lanes |= renderLanes;
	  var alternate = fiber.alternate;
	  null !== alternate && (alternate.lanes |= renderLanes);
	  scheduleContextWorkOnParentPath(fiber.return, renderLanes, propagationRoot);
	}
	function findLastContentRow(firstChild) {
	  for (var lastContentRow = null; null !== firstChild; ) {
	    var currentRow = firstChild.alternate;
	    null !== currentRow &&
	      null === findFirstSuspended(currentRow) &&
	      (lastContentRow = firstChild);
	    firstChild = firstChild.sibling;
	  }
	  return lastContentRow;
	}
	function initSuspenseListRenderState(
	  workInProgress,
	  isBackwards,
	  tail,
	  lastContentRow,
	  tailMode,
	  treeForkCount
	) {
	  var renderState = workInProgress.memoizedState;
	  null === renderState
	    ? (workInProgress.memoizedState = {
	        isBackwards: isBackwards,
	        rendering: null,
	        renderingStartTime: 0,
	        last: lastContentRow,
	        tail: tail,
	        tailMode: tailMode,
	        treeForkCount: treeForkCount
	      })
	    : ((renderState.isBackwards = isBackwards),
	      (renderState.rendering = null),
	      (renderState.renderingStartTime = 0),
	      (renderState.last = lastContentRow),
	      (renderState.tail = tail),
	      (renderState.tailMode = tailMode),
	      (renderState.treeForkCount = treeForkCount));
	}
	function reverseChildren(fiber) {
	  var row = fiber.child;
	  for (fiber.child = null; null !== row; ) {
	    var nextRow = row.sibling;
	    row.sibling = fiber.child;
	    fiber.child = row;
	    row = nextRow;
	  }
	}
	function updateSuspenseListComponent(current, workInProgress, renderLanes) {
	  var nextProps = workInProgress.pendingProps,
	    revealOrder = nextProps.revealOrder,
	    tailMode = nextProps.tail;
	  nextProps = nextProps.children;
	  var suspenseContext = suspenseStackCursor.current;
	  if (workInProgress.flags & 128)
	    return pushSuspenseListContext(workInProgress, suspenseContext), null;
	  var shouldForceFallback = 0 !== (suspenseContext & 2);
	  shouldForceFallback
	    ? ((suspenseContext = (suspenseContext & 1) | 2),
	      (workInProgress.flags |= 128))
	    : (suspenseContext &= 1);
	  pushSuspenseListContext(workInProgress, suspenseContext);
	  "backwards" === revealOrder && null !== current
	    ? (reverseChildren(current),
	      reconcileChildren(current, workInProgress, nextProps, renderLanes),
	      reverseChildren(current))
	    : reconcileChildren(current, workInProgress, nextProps, renderLanes);
	  nextProps = isHydrating ? treeForkCount : 0;
	  if (!shouldForceFallback && null !== current && 0 !== (current.flags & 128))
	    a: for (current = workInProgress.child; null !== current; ) {
	      if (13 === current.tag)
	        null !== current.memoizedState &&
	          scheduleSuspenseWorkOnFiber(current, renderLanes, workInProgress);
	      else if (19 === current.tag)
	        scheduleSuspenseWorkOnFiber(current, renderLanes, workInProgress);
	      else if (null !== current.child) {
	        current.child.return = current;
	        current = current.child;
	        continue;
	      }
	      if (current === workInProgress) break a;
	      for (; null === current.sibling; ) {
	        if (null === current.return || current.return === workInProgress)
	          break a;
	        current = current.return;
	      }
	      current.sibling.return = current.return;
	      current = current.sibling;
	    }
	  switch (revealOrder) {
	    case "backwards":
	      renderLanes = findLastContentRow(workInProgress.child);
	      null === renderLanes
	        ? ((revealOrder = workInProgress.child), (workInProgress.child = null))
	        : ((revealOrder = renderLanes.sibling),
	          (renderLanes.sibling = null),
	          reverseChildren(workInProgress));
	      initSuspenseListRenderState(
	        workInProgress,
	        true,
	        revealOrder,
	        null,
	        tailMode,
	        nextProps
	      );
	      break;
	    case "unstable_legacy-backwards":
	      renderLanes = null;
	      revealOrder = workInProgress.child;
	      for (workInProgress.child = null; null !== revealOrder; ) {
	        current = revealOrder.alternate;
	        if (null !== current && null === findFirstSuspended(current)) {
	          workInProgress.child = revealOrder;
	          break;
	        }
	        current = revealOrder.sibling;
	        revealOrder.sibling = renderLanes;
	        renderLanes = revealOrder;
	        revealOrder = current;
	      }
	      initSuspenseListRenderState(
	        workInProgress,
	        true,
	        renderLanes,
	        null,
	        tailMode,
	        nextProps
	      );
	      break;
	    case "together":
	      initSuspenseListRenderState(
	        workInProgress,
	        false,
	        null,
	        null,
	        void 0,
	        nextProps
	      );
	      break;
	    case "independent":
	      workInProgress.memoizedState = null;
	      break;
	    default:
	      (renderLanes = findLastContentRow(workInProgress.child)),
	        null === renderLanes
	          ? ((revealOrder = workInProgress.child),
	            (workInProgress.child = null))
	          : ((revealOrder = renderLanes.sibling), (renderLanes.sibling = null)),
	        initSuspenseListRenderState(
	          workInProgress,
	          false,
	          revealOrder,
	          renderLanes,
	          tailMode,
	          nextProps
	        );
	  }
	  return workInProgress.child;
	}
	function updateContextProvider(current, workInProgress, renderLanes) {
	  var newProps = workInProgress.pendingProps;
	  pushProvider(workInProgress, workInProgress.type, newProps.value);
	  reconcileChildren(current, workInProgress, newProps.children, renderLanes);
	  return workInProgress.child;
	}
	function bailoutOnAlreadyFinishedWork(current, workInProgress, renderLanes) {
	  null !== current && (workInProgress.dependencies = current.dependencies);
	  workInProgressRootSkippedLanes |= workInProgress.lanes;
	  if (0 === (renderLanes & workInProgress.childLanes))
	    if (null !== current) {
	      if (
	        (propagateParentContextChanges(
	          current,
	          workInProgress,
	          renderLanes,
	          false
	        ),
	        0 === (renderLanes & workInProgress.childLanes))
	      )
	        return null;
	    } else return null;
	  if (null !== current && workInProgress.child !== current.child)
	    throw Error(formatProdErrorMessage(153));
	  if (null !== workInProgress.child) {
	    current = workInProgress.child;
	    renderLanes = createWorkInProgress(current, current.pendingProps);
	    workInProgress.child = renderLanes;
	    for (renderLanes.return = workInProgress; null !== current.sibling; )
	      (current = current.sibling),
	        (renderLanes = renderLanes.sibling =
	          createWorkInProgress(current, current.pendingProps)),
	        (renderLanes.return = workInProgress);
	    renderLanes.sibling = null;
	  }
	  return workInProgress.child;
	}
	function checkScheduledUpdateOrContext(current, renderLanes) {
	  if (0 !== (current.lanes & renderLanes)) return true;
	  current = current.dependencies;
	  return null !== current && checkIfContextChanged(current) ? true : false;
	}
	function attemptEarlyBailoutIfNoScheduledUpdate(
	  current,
	  workInProgress,
	  renderLanes
	) {
	  switch (workInProgress.tag) {
	    case 3:
	      pushHostContainer(workInProgress, workInProgress.stateNode.containerInfo);
	      pushProvider(workInProgress, CacheContext, current.memoizedState.cache);
	      resetHydrationState();
	      break;
	    case 27:
	    case 5:
	      pushHostContext(workInProgress);
	      break;
	    case 4:
	      pushHostContainer(workInProgress, workInProgress.stateNode.containerInfo);
	      break;
	    case 10:
	      pushProvider(
	        workInProgress,
	        workInProgress.type,
	        workInProgress.memoizedProps.value
	      );
	      break;
	    case 31:
	      if (null !== workInProgress.memoizedState)
	        return (
	          (workInProgress.flags |= 128),
	          pushDehydratedActivitySuspenseHandler(workInProgress),
	          null
	        );
	      break;
	    case 13:
	      var state$108 = workInProgress.memoizedState;
	      if (null !== state$108) {
	        if (null !== state$108.dehydrated)
	          return (
	            pushPrimaryTreeSuspenseHandler(workInProgress),
	            (workInProgress.flags |= 128),
	            null
	          );
	        state$108 = propagateParentContextChanges(
	          current,
	          workInProgress,
	          renderLanes,
	          false
	        );
	        var primaryChildLanes = workInProgress.child.childLanes;
	        if (state$108 || 0 !== (renderLanes & primaryChildLanes))
	          return updateSuspenseComponent(current, workInProgress, renderLanes);
	        pushPrimaryTreeSuspenseHandler(workInProgress);
	        current = bailoutOnAlreadyFinishedWork(
	          current,
	          workInProgress,
	          renderLanes
	        );
	        return null !== current ? current.sibling : null;
	      }
	      pushPrimaryTreeSuspenseHandler(workInProgress);
	      break;
	    case 19:
	      if (workInProgress.flags & 128)
	        return updateSuspenseListComponent(
	          current,
	          workInProgress,
	          renderLanes
	        );
	      primaryChildLanes = 0 !== (current.flags & 128);
	      state$108 = 0 !== (renderLanes & workInProgress.childLanes);
	      state$108 ||
	        (propagateParentContextChanges(
	          current,
	          workInProgress,
	          renderLanes,
	          false
	        ),
	        (state$108 = 0 !== (renderLanes & workInProgress.childLanes)));
	      if (primaryChildLanes) {
	        if (state$108)
	          return updateSuspenseListComponent(
	            current,
	            workInProgress,
	            renderLanes
	          );
	        workInProgress.flags |= 128;
	      }
	      primaryChildLanes = workInProgress.memoizedState;
	      null !== primaryChildLanes &&
	        ((primaryChildLanes.rendering = null),
	        (primaryChildLanes.tail = null),
	        (primaryChildLanes.lastEffect = null));
	      pushSuspenseListContext(workInProgress, suspenseStackCursor.current);
	      if (state$108) break;
	      else return null;
	    case 22:
	      return (
	        (workInProgress.lanes = 0),
	        updateOffscreenComponent(
	          current,
	          workInProgress,
	          renderLanes,
	          workInProgress.pendingProps
	        )
	      );
	    case 24:
	      pushProvider(workInProgress, CacheContext, current.memoizedState.cache);
	  }
	  return bailoutOnAlreadyFinishedWork(current, workInProgress, renderLanes);
	}
	function beginWork(current, workInProgress, renderLanes) {
	  if (null !== current)
	    if (current.memoizedProps !== workInProgress.pendingProps)
	      didReceiveUpdate = true;
	    else {
	      if (
	        !checkScheduledUpdateOrContext(current, renderLanes) &&
	        0 === (workInProgress.flags & 128)
	      )
	        return (
	          (didReceiveUpdate = false),
	          attemptEarlyBailoutIfNoScheduledUpdate(
	            current,
	            workInProgress,
	            renderLanes
	          )
	        );
	      didReceiveUpdate = 0 !== (current.flags & 131072) ? true : false;
	    }
	  else
	    (didReceiveUpdate = false),
	      isHydrating &&
	        0 !== (workInProgress.flags & 1048576) &&
	        pushTreeId(workInProgress, treeForkCount, workInProgress.index);
	  workInProgress.lanes = 0;
	  switch (workInProgress.tag) {
	    case 16:
	      a: {
	        var props = workInProgress.pendingProps;
	        current = resolveLazy(workInProgress.elementType);
	        workInProgress.type = current;
	        if ("function" === typeof current)
	          shouldConstruct(current)
	            ? ((props = resolveClassComponentProps(current, props)),
	              (workInProgress.tag = 1),
	              (workInProgress = updateClassComponent(
	                null,
	                workInProgress,
	                current,
	                props,
	                renderLanes
	              )))
	            : ((workInProgress.tag = 0),
	              (workInProgress = updateFunctionComponent(
	                null,
	                workInProgress,
	                current,
	                props,
	                renderLanes
	              )));
	        else {
	          if (void 0 !== current && null !== current) {
	            var $$typeof = current.$$typeof;
	            if ($$typeof === REACT_FORWARD_REF_TYPE) {
	              workInProgress.tag = 11;
	              workInProgress = updateForwardRef(
	                null,
	                workInProgress,
	                current,
	                props,
	                renderLanes
	              );
	              break a;
	            } else if ($$typeof === REACT_MEMO_TYPE) {
	              workInProgress.tag = 14;
	              workInProgress = updateMemoComponent(
	                null,
	                workInProgress,
	                current,
	                props,
	                renderLanes
	              );
	              break a;
	            } else if ($$typeof === REACT_CONTEXT_TYPE) {
	              workInProgress.tag = 10;
	              workInProgress.type = current;
	              workInProgress = updateContextProvider(
	                null,
	                workInProgress,
	                renderLanes
	              );
	              break a;
	            }
	          }
	          workInProgress = getComponentNameFromType(current) || current;
	          throw Error(formatProdErrorMessage(306, workInProgress, ""));
	        }
	      }
	      return workInProgress;
	    case 0:
	      return updateFunctionComponent(
	        current,
	        workInProgress,
	        workInProgress.type,
	        workInProgress.pendingProps,
	        renderLanes
	      );
	    case 1:
	      return (
	        (props = workInProgress.type),
	        ($$typeof = resolveClassComponentProps(
	          props,
	          workInProgress.pendingProps
	        )),
	        updateClassComponent(
	          current,
	          workInProgress,
	          props,
	          $$typeof,
	          renderLanes
	        )
	      );
	    case 3:
	      a: {
	        pushHostContainer(
	          workInProgress,
	          workInProgress.stateNode.containerInfo
	        );
	        if (null === current) throw Error(formatProdErrorMessage(387));
	        props = workInProgress.pendingProps;
	        var prevState = workInProgress.memoizedState;
	        $$typeof = prevState.element;
	        cloneUpdateQueue(current, workInProgress);
	        processUpdateQueue(workInProgress, props, null, renderLanes);
	        var nextState = workInProgress.memoizedState;
	        props = nextState.cache;
	        pushProvider(workInProgress, CacheContext, props);
	        props !== prevState.cache &&
	          propagateContextChanges(
	            workInProgress,
	            [CacheContext],
	            renderLanes,
	            true
	          );
	        suspendIfUpdateReadFromEntangledAsyncAction();
	        props = nextState.element;
	        if (prevState.isDehydrated)
	          if (
	            ((prevState = {
	              element: props,
	              isDehydrated: false,
	              cache: nextState.cache
	            }),
	            (workInProgress.updateQueue.baseState = prevState),
	            (workInProgress.memoizedState = prevState),
	            workInProgress.flags & 256)
	          ) {
	            workInProgress = mountHostRootWithoutHydrating(
	              current,
	              workInProgress,
	              props,
	              renderLanes
	            );
	            break a;
	          } else if (props !== $$typeof) {
	            $$typeof = createCapturedValueAtFiber(
	              Error(formatProdErrorMessage(424)),
	              workInProgress
	            );
	            queueHydrationError($$typeof);
	            workInProgress = mountHostRootWithoutHydrating(
	              current,
	              workInProgress,
	              props,
	              renderLanes
	            );
	            break a;
	          } else {
	            current = workInProgress.stateNode.containerInfo;
	            switch (current.nodeType) {
	              case 9:
	                current = current.body;
	                break;
	              default:
	                current =
	                  "HTML" === current.nodeName
	                    ? current.ownerDocument.body
	                    : current;
	            }
	            nextHydratableInstance = getNextHydratable(current.firstChild);
	            hydrationParentFiber = workInProgress;
	            isHydrating = true;
	            hydrationErrors = null;
	            rootOrSingletonContext = true;
	            renderLanes = mountChildFibers(
	              workInProgress,
	              null,
	              props,
	              renderLanes
	            );
	            for (workInProgress.child = renderLanes; renderLanes; )
	              (renderLanes.flags = (renderLanes.flags & -3) | 134221824),
	                (renderLanes = renderLanes.sibling);
	          }
	        else {
	          resetHydrationState();
	          if (props === $$typeof) {
	            workInProgress = bailoutOnAlreadyFinishedWork(
	              current,
	              workInProgress,
	              renderLanes
	            );
	            break a;
	          }
	          reconcileChildren(current, workInProgress, props, renderLanes);
	        }
	        workInProgress = workInProgress.child;
	      }
	      return workInProgress;
	    case 26:
	      return (
	        markRef(current, workInProgress),
	        null === current
	          ? (renderLanes = getResource(
	              workInProgress.type,
	              null,
	              workInProgress.pendingProps,
	              null
	            ))
	            ? (workInProgress.memoizedState = renderLanes)
	            : isHydrating ||
	              (workInProgress.stateNode = createHoistableInstance(
	                workInProgress.type,
	                workInProgress.pendingProps,
	                rootInstanceStackCursor.current,
	                workInProgress
	              ))
	          : (workInProgress.memoizedState = getResource(
	              workInProgress.type,
	              current.memoizedProps,
	              workInProgress.pendingProps,
	              current.memoizedState
	            )),
	        null
	      );
	    case 27:
	      return (
	        pushHostContext(workInProgress),
	        null === current &&
	          isHydrating &&
	          ((props = workInProgress.stateNode =
	            resolveSingletonInstance(
	              workInProgress.type,
	              workInProgress.pendingProps,
	              rootInstanceStackCursor.current
	            )),
	          (hydrationParentFiber = workInProgress),
	          (rootOrSingletonContext = true),
	          ($$typeof = nextHydratableInstance),
	          isSingletonScope(workInProgress.type)
	            ? ((previousHydratableOnEnteringScopedSingleton = $$typeof),
	              (nextHydratableInstance = getNextHydratable(props.firstChild)))
	            : (nextHydratableInstance = $$typeof)),
	        reconcileChildren(
	          current,
	          workInProgress,
	          workInProgress.pendingProps.children,
	          renderLanes
	        ),
	        markRef(current, workInProgress),
	        null === current && (workInProgress.flags |= 4194304),
	        workInProgress.child
	      );
	    case 5:
	      if (null === current && isHydrating) {
	        if (($$typeof = props = nextHydratableInstance))
	          (props = canHydrateInstance(
	            props,
	            workInProgress.type,
	            workInProgress.pendingProps,
	            rootOrSingletonContext
	          )),
	            null !== props
	              ? ((workInProgress.stateNode = props),
	                (hydrationParentFiber = workInProgress),
	                (nextHydratableInstance = getNextHydratable(props.firstChild)),
	                (rootOrSingletonContext = false),
	                ($$typeof = true))
	              : ($$typeof = false);
	        $$typeof || throwOnHydrationMismatch(workInProgress);
	      }
	      pushHostContext(workInProgress);
	      $$typeof = workInProgress.type;
	      prevState = workInProgress.pendingProps;
	      nextState = null !== current ? current.memoizedProps : null;
	      props = prevState.children;
	      shouldSetTextContent($$typeof, prevState)
	        ? (props = null)
	        : null !== nextState &&
	          shouldSetTextContent($$typeof, nextState) &&
	          (workInProgress.flags |= 32);
	      null !== workInProgress.memoizedState &&
	        (($$typeof = renderWithHooks(
	          current,
	          workInProgress,
	          TransitionAwareHostComponent,
	          null,
	          null,
	          renderLanes
	        )),
	        (HostTransitionContext._currentValue = $$typeof));
	      markRef(current, workInProgress);
	      reconcileChildren(current, workInProgress, props, renderLanes);
	      return workInProgress.child;
	    case 6:
	      if (null === current && isHydrating) {
	        if ((current = renderLanes = nextHydratableInstance))
	          (renderLanes = canHydrateTextInstance(
	            renderLanes,
	            workInProgress.pendingProps,
	            rootOrSingletonContext
	          )),
	            null !== renderLanes
	              ? ((workInProgress.stateNode = renderLanes),
	                (hydrationParentFiber = workInProgress),
	                (nextHydratableInstance = null),
	                (current = true))
	              : (current = false);
	        current || throwOnHydrationMismatch(workInProgress);
	      }
	      return null;
	    case 13:
	      return updateSuspenseComponent(current, workInProgress, renderLanes);
	    case 4:
	      return (
	        pushHostContainer(
	          workInProgress,
	          workInProgress.stateNode.containerInfo
	        ),
	        (props = workInProgress.pendingProps),
	        null === current
	          ? (workInProgress.child = reconcileChildFibers(
	              workInProgress,
	              null,
	              props,
	              renderLanes
	            ))
	          : reconcileChildren(current, workInProgress, props, renderLanes),
	        workInProgress.child
	      );
	    case 11:
	      return updateForwardRef(
	        current,
	        workInProgress,
	        workInProgress.type,
	        workInProgress.pendingProps,
	        renderLanes
	      );
	    case 7:
	      return (
	        (props = workInProgress.pendingProps),
	        markRef(current, workInProgress),
	        reconcileChildren(current, workInProgress, props, renderLanes),
	        workInProgress.child
	      );
	    case 8:
	      return (
	        reconcileChildren(
	          current,
	          workInProgress,
	          workInProgress.pendingProps.children,
	          renderLanes
	        ),
	        workInProgress.child
	      );
	    case 12:
	      return (
	        reconcileChildren(
	          current,
	          workInProgress,
	          workInProgress.pendingProps.children,
	          renderLanes
	        ),
	        workInProgress.child
	      );
	    case 10:
	      return updateContextProvider(current, workInProgress, renderLanes);
	    case 9:
	      return (
	        ($$typeof = workInProgress.type._context),
	        (props = workInProgress.pendingProps.children),
	        prepareToReadContext(workInProgress),
	        ($$typeof = readContext($$typeof)),
	        (props = props($$typeof)),
	        (workInProgress.flags |= 1),
	        reconcileChildren(current, workInProgress, props, renderLanes),
	        workInProgress.child
	      );
	    case 14:
	      return updateMemoComponent(
	        current,
	        workInProgress,
	        workInProgress.type,
	        workInProgress.pendingProps,
	        renderLanes
	      );
	    case 15:
	      return updateSimpleMemoComponent(
	        current,
	        workInProgress,
	        workInProgress.type,
	        workInProgress.pendingProps,
	        renderLanes
	      );
	    case 19:
	      return updateSuspenseListComponent(current, workInProgress, renderLanes);
	    case 31:
	      return updateActivityComponent(current, workInProgress, renderLanes);
	    case 22:
	      return updateOffscreenComponent(
	        current,
	        workInProgress,
	        renderLanes,
	        workInProgress.pendingProps
	      );
	    case 24:
	      return (
	        prepareToReadContext(workInProgress),
	        (props = readContext(CacheContext)),
	        null === current
	          ? (($$typeof = peekCacheFromPool()),
	            null === $$typeof &&
	              (($$typeof = workInProgressRoot),
	              (prevState = createCache()),
	              ($$typeof.pooledCache = prevState),
	              prevState.refCount++,
	              null !== prevState && ($$typeof.pooledCacheLanes |= renderLanes),
	              ($$typeof = prevState)),
	            (workInProgress.memoizedState = { parent: props, cache: $$typeof }),
	            initializeUpdateQueue(workInProgress),
	            pushProvider(workInProgress, CacheContext, $$typeof))
	          : (0 !== (current.lanes & renderLanes) &&
	              (cloneUpdateQueue(current, workInProgress),
	              processUpdateQueue(workInProgress, null, null, renderLanes),
	              suspendIfUpdateReadFromEntangledAsyncAction()),
	            ($$typeof = current.memoizedState),
	            (prevState = workInProgress.memoizedState),
	            $$typeof.parent !== props
	              ? (($$typeof = { parent: props, cache: props }),
	                (workInProgress.memoizedState = $$typeof),
	                0 === workInProgress.lanes &&
	                  (workInProgress.memoizedState =
	                    workInProgress.updateQueue.baseState =
	                      $$typeof),
	                pushProvider(workInProgress, CacheContext, props))
	              : ((props = prevState.cache),
	                pushProvider(workInProgress, CacheContext, props),
	                props !== $$typeof.cache &&
	                  propagateContextChanges(
	                    workInProgress,
	                    [CacheContext],
	                    renderLanes,
	                    true
	                  ))),
	        reconcileChildren(
	          current,
	          workInProgress,
	          workInProgress.pendingProps.children,
	          renderLanes
	        ),
	        workInProgress.child
	      );
	    case 30:
	      return (
	        null === workInProgress.stateNode &&
	          (workInProgress.stateNode = {
	            autoName: null,
	            paired: null,
	            clones: null,
	            ref: null
	          }),
	        (props = workInProgress.pendingProps),
	        null != props.name && "auto" !== props.name
	          ? (workInProgress.flags |= null === current ? 18882560 : 18874368)
	          : isHydrating && pushMaterializedTreeId(workInProgress),
	        null !== current && current.memoizedProps.name !== props.name
	          ? (workInProgress.flags |= 4194816)
	          : markRef(current, workInProgress),
	        reconcileChildren(current, workInProgress, props.children, renderLanes),
	        workInProgress.child
	      );
	    case 29:
	      throw workInProgress.pendingProps;
	  }
	  throw Error(formatProdErrorMessage(156, workInProgress.tag));
	}
	function markUpdate(workInProgress) {
	  workInProgress.flags |= 4;
	}
	function preloadInstanceAndSuspendIfNeeded(
	  workInProgress,
	  type,
	  oldProps,
	  newProps,
	  renderLanes
	) {
	  var JSCompiler_temp;
	  if ((JSCompiler_temp = 0 !== (workInProgress.mode & 32)))
	    JSCompiler_temp =
	      null === oldProps
	        ? maySuspendCommit(type, newProps)
	        : maySuspendCommit(type, newProps) &&
	          (newProps.src !== oldProps.src ||
	            newProps.srcSet !== oldProps.srcSet);
	  if (JSCompiler_temp) {
	    if (
	      ((workInProgress.flags |= 16777216),
	      (renderLanes & 335544128) === renderLanes)
	    )
	      if (workInProgress.stateNode.complete) workInProgress.flags |= 8192;
	      else if (shouldRemainOnPreviousScreen()) workInProgress.flags |= 8192;
	      else
	        throw (
	          ((suspendedThenable = noopSuspenseyCommitThenable),
	          SuspenseyCommitException)
	        );
	  } else workInProgress.flags &= -16777217;
	}
	function preloadResourceAndSuspendIfNeeded(workInProgress, resource) {
	  if ("stylesheet" !== resource.type || 0 !== (resource.state.loading & 4))
	    workInProgress.flags &= -16777217;
	  else if (((workInProgress.flags |= 16777216), !preloadResource(resource)))
	    if (shouldRemainOnPreviousScreen()) workInProgress.flags |= 8192;
	    else
	      throw (
	        ((suspendedThenable = noopSuspenseyCommitThenable),
	        SuspenseyCommitException)
	      );
	}
	function scheduleRetryEffect(workInProgress, retryQueue) {
	  null !== retryQueue && (workInProgress.flags |= 4);
	  workInProgress.flags & 16384 &&
	    ((retryQueue =
	      22 !== workInProgress.tag ? claimNextRetryLane() : 536870912),
	    (workInProgress.lanes |= retryQueue),
	    (workInProgressSuspendedRetryLanes |= retryQueue));
	}
	function cutOffTailIfNeeded(renderState, hasRenderedATailFallback) {
	  if (!isHydrating)
	    switch (renderState.tailMode) {
	      case "visible":
	        break;
	      case "collapsed":
	        for (
	          var tailNode = renderState.tail, lastTailNode = null;
	          null !== tailNode;

	        )
	          null !== tailNode.alternate && (lastTailNode = tailNode),
	            (tailNode = tailNode.sibling);
	        null === lastTailNode
	          ? hasRenderedATailFallback || null === renderState.tail
	            ? (renderState.tail = null)
	            : (renderState.tail.sibling = null)
	          : (lastTailNode.sibling = null);
	        break;
	      default:
	        hasRenderedATailFallback = renderState.tail;
	        for (tailNode = null; null !== hasRenderedATailFallback; )
	          null !== hasRenderedATailFallback.alternate &&
	            (tailNode = hasRenderedATailFallback),
	            (hasRenderedATailFallback = hasRenderedATailFallback.sibling);
	        null === tailNode
	          ? (renderState.tail = null)
	          : (tailNode.sibling = null);
	    }
	}
	function bubbleProperties(completedWork) {
	  var didBailout =
	      null !== completedWork.alternate &&
	      completedWork.alternate.child === completedWork.child,
	    newChildLanes = 0,
	    subtreeFlags = 0;
	  if (didBailout)
	    for (var child$113 = completedWork.child; null !== child$113; )
	      (newChildLanes |= child$113.lanes | child$113.childLanes),
	        (subtreeFlags |= child$113.subtreeFlags & 1206910976),
	        (subtreeFlags |= child$113.flags & 1206910976),
	        (child$113.return = completedWork),
	        (child$113 = child$113.sibling);
	  else
	    for (child$113 = completedWork.child; null !== child$113; )
	      (newChildLanes |= child$113.lanes | child$113.childLanes),
	        (subtreeFlags |= child$113.subtreeFlags),
	        (subtreeFlags |= child$113.flags),
	        (child$113.return = completedWork),
	        (child$113 = child$113.sibling);
	  completedWork.subtreeFlags |= subtreeFlags;
	  completedWork.childLanes = newChildLanes;
	  return didBailout;
	}
	function completeWork(current, workInProgress, renderLanes) {
	  var newProps = workInProgress.pendingProps;
	  popTreeContext(workInProgress);
	  switch (workInProgress.tag) {
	    case 16:
	    case 15:
	    case 0:
	    case 11:
	    case 7:
	    case 8:
	    case 12:
	    case 9:
	    case 14:
	      return bubbleProperties(workInProgress), null;
	    case 1:
	      return bubbleProperties(workInProgress), null;
	    case 3:
	      renderLanes = workInProgress.stateNode;
	      newProps = null;
	      null !== current && (newProps = current.memoizedState.cache);
	      workInProgress.memoizedState.cache !== newProps &&
	        (workInProgress.flags |= 2048);
	      popProvider(CacheContext);
	      popHostContainer();
	      renderLanes.pendingContext &&
	        ((renderLanes.context = renderLanes.pendingContext),
	        (renderLanes.pendingContext = null));
	      if (null === current || null === current.child)
	        popHydrationState(workInProgress)
	          ? markUpdate(workInProgress)
	          : null === current ||
	            (current.memoizedState.isDehydrated &&
	              0 === (workInProgress.flags & 256)) ||
	            ((workInProgress.flags |= 1024),
	            upgradeHydrationErrorsToRecoverable());
	      bubbleProperties(workInProgress);
	      return null;
	    case 26:
	      var type = workInProgress.type,
	        nextResource = workInProgress.memoizedState;
	      null === current
	        ? (markUpdate(workInProgress),
	          null !== nextResource
	            ? (bubbleProperties(workInProgress),
	              preloadResourceAndSuspendIfNeeded(workInProgress, nextResource))
	            : (bubbleProperties(workInProgress),
	              preloadInstanceAndSuspendIfNeeded(
	                workInProgress,
	                type,
	                null,
	                newProps,
	                renderLanes
	              )))
	        : nextResource
	          ? nextResource !== current.memoizedState
	            ? (markUpdate(workInProgress),
	              bubbleProperties(workInProgress),
	              preloadResourceAndSuspendIfNeeded(workInProgress, nextResource))
	            : (bubbleProperties(workInProgress),
	              (workInProgress.flags &= -16777217))
	          : ((current = current.memoizedProps),
	            current !== newProps && markUpdate(workInProgress),
	            bubbleProperties(workInProgress),
	            preloadInstanceAndSuspendIfNeeded(
	              workInProgress,
	              type,
	              current,
	              newProps,
	              renderLanes
	            ));
	      return null;
	    case 27:
	      popHostContext(workInProgress);
	      renderLanes = rootInstanceStackCursor.current;
	      type = workInProgress.type;
	      if (null !== current && null != workInProgress.stateNode)
	        current.memoizedProps !== newProps && markUpdate(workInProgress);
	      else {
	        if (!newProps) {
	          if (null === workInProgress.stateNode)
	            throw Error(formatProdErrorMessage(166));
	          bubbleProperties(workInProgress);
	          workInProgress.subtreeFlags &= -33554433;
	          return null;
	        }
	        current = contextStackCursor.current;
	        popHydrationState(workInProgress)
	          ? prepareToHydrateHostInstance(workInProgress)
	          : ((current = resolveSingletonInstance(type, newProps, renderLanes)),
	            (workInProgress.stateNode = current),
	            markUpdate(workInProgress));
	      }
	      bubbleProperties(workInProgress);
	      workInProgress.subtreeFlags &= -33554433;
	      return null;
	    case 5:
	      popHostContext(workInProgress);
	      type = workInProgress.type;
	      if (null !== current && null != workInProgress.stateNode)
	        current.memoizedProps !== newProps && markUpdate(workInProgress);
	      else {
	        if (!newProps) {
	          if (null === workInProgress.stateNode)
	            throw Error(formatProdErrorMessage(166));
	          bubbleProperties(workInProgress);
	          workInProgress.subtreeFlags &= -33554433;
	          return null;
	        }
	        nextResource = contextStackCursor.current;
	        if (popHydrationState(workInProgress))
	          prepareToHydrateHostInstance(workInProgress);
	        else {
	          var ownerDocument = getOwnerDocumentFromRootContainer(
	            rootInstanceStackCursor.current
	          );
	          switch (nextResource) {
	            case 1:
	              nextResource = ownerDocument.createElementNS(
	                "http://www.w3.org/2000/svg",
	                type
	              );
	              break;
	            case 2:
	              nextResource = ownerDocument.createElementNS(
	                "http://www.w3.org/1998/Math/MathML",
	                type
	              );
	              break;
	            default:
	              switch (type) {
	                case "svg":
	                  nextResource = ownerDocument.createElementNS(
	                    "http://www.w3.org/2000/svg",
	                    type
	                  );
	                  break;
	                case "math":
	                  nextResource = ownerDocument.createElementNS(
	                    "http://www.w3.org/1998/Math/MathML",
	                    type
	                  );
	                  break;
	                case "script":
	                  nextResource = ownerDocument.createElement("div");
	                  nextResource.innerHTML = "<script>\x3c/script>";
	                  nextResource = nextResource.removeChild(
	                    nextResource.firstChild
	                  );
	                  break;
	                case "select":
	                  nextResource =
	                    "string" === typeof newProps.is
	                      ? ownerDocument.createElement("select", {
	                          is: newProps.is
	                        })
	                      : ownerDocument.createElement("select");
	                  newProps.multiple
	                    ? (nextResource.multiple = true)
	                    : newProps.size && (nextResource.size = newProps.size);
	                  break;
	                default:
	                  nextResource =
	                    "string" === typeof newProps.is
	                      ? ownerDocument.createElement(type, { is: newProps.is })
	                      : ownerDocument.createElement(type);
	              }
	          }
	          nextResource[internalInstanceKey] = workInProgress;
	          nextResource[internalPropsKey] = newProps;
	          a: for (
	            ownerDocument = workInProgress.child;
	            null !== ownerDocument;

	          ) {
	            if (5 === ownerDocument.tag || 6 === ownerDocument.tag)
	              nextResource.appendChild(ownerDocument.stateNode);
	            else if (
	              4 !== ownerDocument.tag &&
	              27 !== ownerDocument.tag &&
	              null !== ownerDocument.child
	            ) {
	              ownerDocument.child.return = ownerDocument;
	              ownerDocument = ownerDocument.child;
	              continue;
	            }
	            if (ownerDocument === workInProgress) break a;
	            for (; null === ownerDocument.sibling; ) {
	              if (
	                null === ownerDocument.return ||
	                ownerDocument.return === workInProgress
	              )
	                break a;
	              ownerDocument = ownerDocument.return;
	            }
	            ownerDocument.sibling.return = ownerDocument.return;
	            ownerDocument = ownerDocument.sibling;
	          }
	          workInProgress.stateNode = nextResource;
	          a: switch (
	            (setInitialProperties(nextResource, type, newProps), type)
	          ) {
	            case "button":
	            case "input":
	            case "select":
	            case "textarea":
	              newProps = !!newProps.autoFocus;
	              break a;
	            case "img":
	              newProps = true;
	              break a;
	            default:
	              newProps = false;
	          }
	          newProps && markUpdate(workInProgress);
	        }
	      }
	      bubbleProperties(workInProgress);
	      workInProgress.subtreeFlags &= -33554433;
	      preloadInstanceAndSuspendIfNeeded(
	        workInProgress,
	        workInProgress.type,
	        null === current ? null : current.memoizedProps,
	        workInProgress.pendingProps,
	        renderLanes
	      );
	      return null;
	    case 6:
	      if (current && null != workInProgress.stateNode)
	        current.memoizedProps !== newProps && markUpdate(workInProgress);
	      else {
	        if ("string" !== typeof newProps && null === workInProgress.stateNode)
	          throw Error(formatProdErrorMessage(166));
	        current = rootInstanceStackCursor.current;
	        if (popHydrationState(workInProgress)) {
	          current = workInProgress.stateNode;
	          renderLanes = workInProgress.memoizedProps;
	          newProps = null;
	          type = hydrationParentFiber;
	          if (null !== type)
	            switch (type.tag) {
	              case 27:
	              case 5:
	                newProps = type.memoizedProps;
	            }
	          current[internalInstanceKey] = workInProgress;
	          current =
	            current.nodeValue === renderLanes ||
	            (null !== newProps && true === newProps.suppressHydrationWarning) ||
	            checkForUnmatchedText(current.nodeValue, renderLanes)
	              ? true
	              : false;
	          current || throwOnHydrationMismatch(workInProgress, true);
	        } else
	          (current =
	            getOwnerDocumentFromRootContainer(current).createTextNode(
	              newProps
	            )),
	            (current[internalInstanceKey] = workInProgress),
	            (workInProgress.stateNode = current);
	      }
	      bubbleProperties(workInProgress);
	      return null;
	    case 31:
	      renderLanes = workInProgress.memoizedState;
	      if (null === current || null !== current.memoizedState) {
	        newProps = popHydrationState(workInProgress);
	        if (null !== renderLanes) {
	          if (null === current) {
	            if (!newProps) throw Error(formatProdErrorMessage(318));
	            current = workInProgress.memoizedState;
	            current = null !== current ? current.dehydrated : null;
	            if (!current) throw Error(formatProdErrorMessage(557));
	            current[internalInstanceKey] = workInProgress;
	          } else
	            resetHydrationState(),
	              0 === (workInProgress.flags & 128) &&
	                (workInProgress.memoizedState = null),
	              (workInProgress.flags |= 4);
	          bubbleProperties(workInProgress);
	          current = false;
	        } else
	          (renderLanes = upgradeHydrationErrorsToRecoverable()),
	            null !== current &&
	              null !== current.memoizedState &&
	              (current.memoizedState.hydrationErrors = renderLanes),
	            (current = true);
	        if (!current) {
	          if (workInProgress.flags & 256)
	            return popSuspenseHandler(workInProgress), workInProgress;
	          popSuspenseHandler(workInProgress);
	          return null;
	        }
	        if (0 !== (workInProgress.flags & 128))
	          throw Error(formatProdErrorMessage(558));
	      }
	      bubbleProperties(workInProgress);
	      return null;
	    case 13:
	      newProps = workInProgress.memoizedState;
	      if (
	        null === current ||
	        (null !== current.memoizedState &&
	          null !== current.memoizedState.dehydrated)
	      ) {
	        type = popHydrationState(workInProgress);
	        if (null !== newProps && null !== newProps.dehydrated) {
	          if (null === current) {
	            if (!type) throw Error(formatProdErrorMessage(318));
	            type = workInProgress.memoizedState;
	            type = null !== type ? type.dehydrated : null;
	            if (!type) throw Error(formatProdErrorMessage(317));
	            type[internalInstanceKey] = workInProgress;
	          } else
	            resetHydrationState(),
	              0 === (workInProgress.flags & 128) &&
	                (workInProgress.memoizedState = null),
	              (workInProgress.flags |= 4);
	          bubbleProperties(workInProgress);
	          type = false;
	        } else
	          (type = upgradeHydrationErrorsToRecoverable()),
	            null !== current &&
	              null !== current.memoizedState &&
	              (current.memoizedState.hydrationErrors = type),
	            (type = true);
	        if (!type) {
	          if (workInProgress.flags & 256)
	            return popSuspenseHandler(workInProgress), workInProgress;
	          popSuspenseHandler(workInProgress);
	          return null;
	        }
	      }
	      popSuspenseHandler(workInProgress);
	      if (0 !== (workInProgress.flags & 128))
	        return (workInProgress.lanes = renderLanes), workInProgress;
	      renderLanes = null !== newProps;
	      current = null !== current && null !== current.memoizedState;
	      renderLanes &&
	        ((newProps = workInProgress.child),
	        (type = null),
	        null !== newProps.alternate &&
	          null !== newProps.alternate.memoizedState &&
	          null !== newProps.alternate.memoizedState.cachePool &&
	          (type = newProps.alternate.memoizedState.cachePool.pool),
	        (nextResource = null),
	        null !== newProps.memoizedState &&
	          null !== newProps.memoizedState.cachePool &&
	          (nextResource = newProps.memoizedState.cachePool.pool),
	        nextResource !== type && (newProps.flags |= 2048));
	      renderLanes !== current &&
	        renderLanes &&
	        (workInProgress.child.flags |= 8192);
	      scheduleRetryEffect(workInProgress, workInProgress.updateQueue);
	      bubbleProperties(workInProgress);
	      return null;
	    case 4:
	      return (
	        popHostContainer(),
	        null === current &&
	          listenToAllSupportedEvents(workInProgress.stateNode.containerInfo),
	        (workInProgress.flags |= 67108864),
	        bubbleProperties(workInProgress),
	        null
	      );
	    case 10:
	      return (
	        popProvider(workInProgress.type), bubbleProperties(workInProgress), null
	      );
	    case 19:
	      popSuspenseListContext(workInProgress);
	      newProps = workInProgress.memoizedState;
	      if (null === newProps) return bubbleProperties(workInProgress), null;
	      type = 0 !== (workInProgress.flags & 128);
	      nextResource = newProps.rendering;
	      if (null === nextResource)
	        if (type) cutOffTailIfNeeded(newProps, false);
	        else {
	          if (
	            0 !== workInProgressRootExitStatus ||
	            (null !== current && 0 !== (current.flags & 128))
	          )
	            for (current = workInProgress.child; null !== current; ) {
	              nextResource = findFirstSuspended(current);
	              if (null !== nextResource) {
	                workInProgress.flags |= 128;
	                cutOffTailIfNeeded(newProps, false);
	                current = nextResource.updateQueue;
	                workInProgress.updateQueue = current;
	                scheduleRetryEffect(workInProgress, current);
	                workInProgress.subtreeFlags = 0;
	                current = renderLanes;
	                for (renderLanes = workInProgress.child; null !== renderLanes; )
	                  resetWorkInProgress(renderLanes, current),
	                    (renderLanes = renderLanes.sibling);
	                pushSuspenseListContext(
	                  workInProgress,
	                  (suspenseStackCursor.current & 1) | 2
	                );
	                isHydrating &&
	                  pushTreeFork(workInProgress, newProps.treeForkCount);
	                return workInProgress.child;
	              }
	              current = current.sibling;
	            }
	          null !== newProps.tail &&
	            now() > workInProgressRootRenderTargetTime &&
	            ((workInProgress.flags |= 128),
	            (type = true),
	            cutOffTailIfNeeded(newProps, false),
	            (workInProgress.lanes = 4194304));
	        }
	      else {
	        if (!type)
	          if (
	            ((current = findFirstSuspended(nextResource)), null !== current)
	          ) {
	            if (
	              ((workInProgress.flags |= 128),
	              (type = true),
	              (current = current.updateQueue),
	              (workInProgress.updateQueue = current),
	              scheduleRetryEffect(workInProgress, current),
	              cutOffTailIfNeeded(newProps, true),
	              null === newProps.tail &&
	                "collapsed" !== newProps.tailMode &&
	                "visible" !== newProps.tailMode &&
	                !nextResource.alternate &&
	                !isHydrating)
	            )
	              return bubbleProperties(workInProgress), null;
	          } else
	            2 * now() - newProps.renderingStartTime >
	              workInProgressRootRenderTargetTime &&
	              536870912 !== renderLanes &&
	              ((workInProgress.flags |= 128),
	              (type = true),
	              cutOffTailIfNeeded(newProps, false),
	              (workInProgress.lanes = 4194304));
	        newProps.isBackwards
	          ? ((nextResource.sibling = workInProgress.child),
	            (workInProgress.child = nextResource))
	          : ((current = newProps.last),
	            null !== current
	              ? (current.sibling = nextResource)
	              : (workInProgress.child = nextResource),
	            (newProps.last = nextResource));
	      }
	      if (null !== newProps.tail) {
	        current = newProps.tail;
	        a: {
	          for (renderLanes = current; null !== renderLanes; ) {
	            if (null !== renderLanes.alternate) {
	              renderLanes = false;
	              break a;
	            }
	            renderLanes = renderLanes.sibling;
	          }
	          renderLanes = true;
	        }
	        newProps.rendering = current;
	        newProps.tail = current.sibling;
	        newProps.renderingStartTime = now();
	        current.sibling = null;
	        nextResource = suspenseStackCursor.current;
	        nextResource = type ? (nextResource & 1) | 2 : nextResource & 1;
	        "visible" === newProps.tailMode ||
	        "collapsed" === newProps.tailMode ||
	        !renderLanes ||
	        isHydrating
	          ? pushSuspenseListContext(workInProgress, nextResource)
	          : ((renderLanes = nextResource),
	            push(suspenseHandlerStackCursor, workInProgress),
	            push(suspenseStackCursor, renderLanes),
	            null === shellBoundary && (shellBoundary = workInProgress));
	        isHydrating && pushTreeFork(workInProgress, newProps.treeForkCount);
	        return current;
	      }
	      bubbleProperties(workInProgress);
	      return null;
	    case 22:
	    case 23:
	      return (
	        popSuspenseHandler(workInProgress),
	        popHiddenContext(),
	        (newProps = null !== workInProgress.memoizedState),
	        null !== current
	          ? (null !== current.memoizedState) !== newProps &&
	            (workInProgress.flags |= 8192)
	          : newProps && (workInProgress.flags |= 8192),
	        newProps
	          ? 0 !== (renderLanes & 536870912) &&
	            0 === (workInProgress.flags & 128) &&
	            (bubbleProperties(workInProgress),
	            workInProgress.subtreeFlags & 6 && (workInProgress.flags |= 8192))
	          : bubbleProperties(workInProgress),
	        (renderLanes = workInProgress.updateQueue),
	        null !== renderLanes &&
	          scheduleRetryEffect(workInProgress, renderLanes.retryQueue),
	        (renderLanes = null),
	        null !== current &&
	          null !== current.memoizedState &&
	          null !== current.memoizedState.cachePool &&
	          (renderLanes = current.memoizedState.cachePool.pool),
	        (newProps = null),
	        null !== workInProgress.memoizedState &&
	          null !== workInProgress.memoizedState.cachePool &&
	          (newProps = workInProgress.memoizedState.cachePool.pool),
	        newProps !== renderLanes && (workInProgress.flags |= 2048),
	        null !== current && pop(resumedCache),
	        null
	      );
	    case 24:
	      return (
	        (renderLanes = null),
	        null !== current && (renderLanes = current.memoizedState.cache),
	        workInProgress.memoizedState.cache !== renderLanes &&
	          (workInProgress.flags |= 2048),
	        popProvider(CacheContext),
	        bubbleProperties(workInProgress),
	        null
	      );
	    case 25:
	      return null;
	    case 30:
	      return (
	        (workInProgress.flags |= 33554432),
	        bubbleProperties(workInProgress),
	        null
	      );
	  }
	  throw Error(formatProdErrorMessage(156, workInProgress.tag));
	}
	function unwindWork(current, workInProgress) {
	  popTreeContext(workInProgress);
	  switch (workInProgress.tag) {
	    case 1:
	      return (
	        (current = workInProgress.flags),
	        current & 65536
	          ? ((workInProgress.flags = (current & -65537) | 128), workInProgress)
	          : null
	      );
	    case 3:
	      return (
	        popProvider(CacheContext),
	        popHostContainer(),
	        (current = workInProgress.flags),
	        0 !== (current & 65536) && 0 === (current & 128)
	          ? ((workInProgress.flags = (current & -65537) | 128), workInProgress)
	          : null
	      );
	    case 26:
	    case 27:
	    case 5:
	      return popHostContext(workInProgress), null;
	    case 31:
	      if (null !== workInProgress.memoizedState) {
	        popSuspenseHandler(workInProgress);
	        if (null === workInProgress.alternate)
	          throw Error(formatProdErrorMessage(340));
	        resetHydrationState();
	      }
	      current = workInProgress.flags;
	      return current & 65536
	        ? ((workInProgress.flags = (current & -65537) | 128), workInProgress)
	        : null;
	    case 13:
	      popSuspenseHandler(workInProgress);
	      current = workInProgress.memoizedState;
	      if (null !== current && null !== current.dehydrated) {
	        if (null === workInProgress.alternate)
	          throw Error(formatProdErrorMessage(340));
	        resetHydrationState();
	      }
	      current = workInProgress.flags;
	      return current & 65536
	        ? ((workInProgress.flags = (current & -65537) | 128), workInProgress)
	        : null;
	    case 19:
	      return (
	        popSuspenseListContext(workInProgress),
	        (current = workInProgress.flags),
	        current & 65536
	          ? ((workInProgress.flags = (current & -65537) | 128),
	            (current = workInProgress.memoizedState),
	            null !== current &&
	              ((current.rendering = null), (current.tail = null)),
	            (workInProgress.flags |= 4),
	            workInProgress)
	          : null
	      );
	    case 4:
	      return popHostContainer(), null;
	    case 10:
	      return popProvider(workInProgress.type), null;
	    case 22:
	    case 23:
	      return (
	        popSuspenseHandler(workInProgress),
	        popHiddenContext(),
	        null !== current && pop(resumedCache),
	        (current = workInProgress.flags),
	        current & 65536
	          ? ((workInProgress.flags = (current & -65537) | 128), workInProgress)
	          : null
	      );
	    case 24:
	      return popProvider(CacheContext), null;
	    case 25:
	      return null;
	    default:
	      return null;
	  }
	}
	function unwindInterruptedWork(current, interruptedWork) {
	  popTreeContext(interruptedWork);
	  switch (interruptedWork.tag) {
	    case 3:
	      popProvider(CacheContext);
	      popHostContainer();
	      break;
	    case 26:
	    case 27:
	    case 5:
	      popHostContext(interruptedWork);
	      break;
	    case 4:
	      popHostContainer();
	      break;
	    case 31:
	      null !== interruptedWork.memoizedState &&
	        popSuspenseHandler(interruptedWork);
	      break;
	    case 13:
	      popSuspenseHandler(interruptedWork);
	      break;
	    case 19:
	      popSuspenseListContext(interruptedWork);
	      break;
	    case 10:
	      popProvider(interruptedWork.type);
	      break;
	    case 22:
	    case 23:
	      popSuspenseHandler(interruptedWork);
	      popHiddenContext();
	      null !== current && pop(resumedCache);
	      break;
	    case 24:
	      popProvider(CacheContext);
	  }
	}
	function commitHookEffectListMount(flags, finishedWork) {
	  try {
	    var updateQueue = finishedWork.updateQueue,
	      lastEffect = null !== updateQueue ? updateQueue.lastEffect : null;
	    if (null !== lastEffect) {
	      var firstEffect = lastEffect.next;
	      updateQueue = firstEffect;
	      do {
	        if ((updateQueue.tag & flags) === flags) {
	          lastEffect = void 0;
	          var create = updateQueue.create,
	            inst = updateQueue.inst;
	          lastEffect = create();
	          inst.destroy = lastEffect;
	        }
	        updateQueue = updateQueue.next;
	      } while (updateQueue !== firstEffect);
	    }
	  } catch (error) {
	    captureCommitPhaseError(finishedWork, finishedWork.return, error);
	  }
	}
	function commitHookEffectListUnmount(
	  flags,
	  finishedWork,
	  nearestMountedAncestor$jscomp$0
	) {
	  try {
	    var updateQueue = finishedWork.updateQueue,
	      lastEffect = null !== updateQueue ? updateQueue.lastEffect : null;
	    if (null !== lastEffect) {
	      var firstEffect = lastEffect.next;
	      updateQueue = firstEffect;
	      do {
	        if ((updateQueue.tag & flags) === flags) {
	          var inst = updateQueue.inst,
	            destroy = inst.destroy;
	          if (void 0 !== destroy) {
	            inst.destroy = void 0;
	            lastEffect = finishedWork;
	            var nearestMountedAncestor = nearestMountedAncestor$jscomp$0,
	              destroy_ = destroy;
	            try {
	              destroy_();
	            } catch (error) {
	              captureCommitPhaseError(
	                lastEffect,
	                nearestMountedAncestor,
	                error
	              );
	            }
	          }
	        }
	        updateQueue = updateQueue.next;
	      } while (updateQueue !== firstEffect);
	    }
	  } catch (error) {
	    captureCommitPhaseError(finishedWork, finishedWork.return, error);
	  }
	}
	function commitClassCallbacks(finishedWork) {
	  var updateQueue = finishedWork.updateQueue;
	  if (null !== updateQueue) {
	    var instance = finishedWork.stateNode;
	    try {
	      commitCallbacks(updateQueue, instance);
	    } catch (error) {
	      captureCommitPhaseError(finishedWork, finishedWork.return, error);
	    }
	  }
	}
	function safelyCallComponentWillUnmount(
	  current,
	  nearestMountedAncestor,
	  instance
	) {
	  instance.props = resolveClassComponentProps(
	    current.type,
	    current.memoizedProps
	  );
	  instance.state = current.memoizedState;
	  try {
	    instance.componentWillUnmount();
	  } catch (error) {
	    captureCommitPhaseError(current, nearestMountedAncestor, error);
	  }
	}
	function safelyAttachRef(current, nearestMountedAncestor) {
	  try {
	    var ref = current.ref;
	    if (null !== ref) {
	      switch (current.tag) {
	        case 26:
	        case 27:
	        case 5:
	          var instanceToUse = current.stateNode;
	          break;
	        case 30:
	          var instance = current.stateNode,
	            name = getViewTransitionName(current.memoizedProps, instance);
	          if (null === instance.ref || instance.ref.name !== name)
	            instance.ref = createViewTransitionInstance(name);
	          instanceToUse = instance.ref;
	          break;
	        case 7:
	          if (null === current.stateNode) {
	            var fragmentInstance = new FragmentInstance(current);
	            traverseVisibleInstancesAndTextInstances(
	              current.child,
	              !1,
	              addFragmentHandleToFiber,
	              fragmentInstance,
	              void 0,
	              void 0
	            );
	            current.stateNode = fragmentInstance;
	          }
	          instanceToUse = current.stateNode;
	          break;
	        default:
	          instanceToUse = current.stateNode;
	      }
	      "function" === typeof ref
	        ? (current.refCleanup = ref(instanceToUse))
	        : (ref.current = instanceToUse);
	    }
	  } catch (error) {
	    captureCommitPhaseError(current, nearestMountedAncestor, error);
	  }
	}
	function safelyDetachRef(current, nearestMountedAncestor) {
	  var ref = current.ref,
	    refCleanup = current.refCleanup;
	  if (null !== ref)
	    if ("function" === typeof refCleanup)
	      try {
	        refCleanup();
	      } catch (error) {
	        captureCommitPhaseError(current, nearestMountedAncestor, error);
	      } finally {
	        (current.refCleanup = null),
	          (current = current.alternate),
	          null != current && (current.refCleanup = null);
	      }
	    else if ("function" === typeof ref)
	      try {
	        ref(null);
	      } catch (error$148) {
	        captureCommitPhaseError(current, nearestMountedAncestor, error$148);
	      }
	    else ref.current = null;
	}
	function commitNewChildToFragmentInstances(fiber, parentFragmentInstances) {
	  if (
	    (5 === fiber.tag || 27 === fiber.tag || 6 === fiber.tag) &&
	    null === fiber.alternate &&
	    null !== parentFragmentInstances
	  )
	    for (var i = 0; i < parentFragmentInstances.length; i++)
	      commitNewChildToFragmentInstance(
	        fiber.stateNode,
	        parentFragmentInstances[i]
	      );
	}
	function commitFragmentInstanceInsertionEffects(fiber) {
	  for (var parent = fiber.return; null !== parent; ) {
	    isFragmentInstanceParent(parent) &&
	      commitNewChildToFragmentInstance(fiber.stateNode, parent.stateNode);
	    if (isFragmentInstanceHostBoundary(parent)) break;
	    parent = parent.return;
	  }
	}
	function commitFragmentInstanceDeletionEffects(fiber) {
	  for (var parent = fiber.return; null !== parent; ) {
	    isFragmentInstanceParent(parent) &&
	      deleteChildFromFragmentInstance(fiber.stateNode, parent.stateNode);
	    if (isFragmentInstanceHostBoundary(parent)) break;
	    parent = parent.return;
	  }
	}
	function isFragmentInstanceHostBoundary(fiber) {
	  return 5 === fiber.tag || 3 === fiber.tag || 27 === fiber.tag;
	}
	function isFragmentInstanceParent(fiber) {
	  return fiber && 7 === fiber.tag && null !== fiber.stateNode;
	}
	function commitHostMount(finishedWork) {
	  var type = finishedWork.type,
	    props = finishedWork.memoizedProps,
	    instance = finishedWork.stateNode;
	  try {
	    a: switch (type) {
	      case "button":
	      case "input":
	      case "select":
	      case "textarea":
	        props.autoFocus && instance.focus();
	        break a;
	      case "img":
	        props.src
	          ? (instance.src = props.src)
	          : props.srcSet && (instance.srcset = props.srcSet);
	    }
	  } catch (error) {
	    captureCommitPhaseError(finishedWork, finishedWork.return, error);
	  }
	}
	function commitHostUpdate(finishedWork, newProps, oldProps) {
	  try {
	    var domElement = finishedWork.stateNode;
	    updateProperties(domElement, finishedWork.type, oldProps, newProps);
	    domElement[internalPropsKey] = newProps;
	  } catch (error) {
	    captureCommitPhaseError(finishedWork, finishedWork.return, error);
	  }
	}
	function isHostParent(fiber) {
	  return (
	    5 === fiber.tag ||
	    3 === fiber.tag ||
	    26 === fiber.tag ||
	    (27 === fiber.tag && isSingletonScope(fiber.type)) ||
	    4 === fiber.tag
	  );
	}
	function getHostSibling(fiber) {
	  a: for (;;) {
	    for (; null === fiber.sibling; ) {
	      if (null === fiber.return || isHostParent(fiber.return)) return null;
	      fiber = fiber.return;
	    }
	    fiber.sibling.return = fiber.return;
	    for (
	      fiber = fiber.sibling;
	      5 !== fiber.tag && 6 !== fiber.tag && 18 !== fiber.tag;

	    ) {
	      if (27 === fiber.tag && isSingletonScope(fiber.type)) continue a;
	      if (fiber.flags & 2) continue a;
	      if (null === fiber.child || 4 === fiber.tag) continue a;
	      else (fiber.child.return = fiber), (fiber = fiber.child);
	    }
	    if (!(fiber.flags & 2)) return fiber.stateNode;
	  }
	}
	function insertOrAppendPlacementNodeIntoContainer(
	  node,
	  before,
	  parent,
	  parentFragmentInstances
	) {
	  var tag = node.tag;
	  if (5 === tag || 6 === tag)
	    (tag = node.stateNode),
	      before
	        ? (9 === parent.nodeType
	            ? parent.body
	            : "HTML" === parent.nodeName
	              ? parent.ownerDocument.body
	              : parent
	          ).insertBefore(tag, before)
	        : ((before =
	            9 === parent.nodeType
	              ? parent.body
	              : "HTML" === parent.nodeName
	                ? parent.ownerDocument.body
	                : parent),
	          before.appendChild(tag),
	          (parent = parent._reactRootContainer),
	          (null !== parent && void 0 !== parent) ||
	            null !== before.onclick ||
	            (before.onclick = noop$1)),
	      commitNewChildToFragmentInstances(node, parentFragmentInstances),
	      (viewTransitionMutationContext = true);
	  else if (
	    4 !== tag &&
	    (27 === tag &&
	      (commitNewChildToFragmentInstances(node, parentFragmentInstances),
	      (parentFragmentInstances = null),
	      isSingletonScope(node.type) &&
	        ((parent = node.stateNode), (before = null))),
	    (node = node.child),
	    null !== node)
	  )
	    for (
	      insertOrAppendPlacementNodeIntoContainer(
	        node,
	        before,
	        parent,
	        parentFragmentInstances
	      ),
	        node = node.sibling;
	      null !== node;

	    )
	      insertOrAppendPlacementNodeIntoContainer(
	        node,
	        before,
	        parent,
	        parentFragmentInstances
	      ),
	        (node = node.sibling);
	}
	function insertOrAppendPlacementNode(
	  node,
	  before,
	  parent,
	  parentFragmentInstances
	) {
	  var tag = node.tag;
	  if (5 === tag || 6 === tag)
	    (tag = node.stateNode),
	      before ? parent.insertBefore(tag, before) : parent.appendChild(tag),
	      commitNewChildToFragmentInstances(node, parentFragmentInstances),
	      (viewTransitionMutationContext = true);
	  else if (
	    4 !== tag &&
	    (27 === tag &&
	      (commitNewChildToFragmentInstances(node, parentFragmentInstances),
	      (parentFragmentInstances = null),
	      isSingletonScope(node.type) && (parent = node.stateNode)),
	    (node = node.child),
	    null !== node)
	  )
	    for (
	      insertOrAppendPlacementNode(
	        node,
	        before,
	        parent,
	        parentFragmentInstances
	      ),
	        node = node.sibling;
	      null !== node;

	    )
	      insertOrAppendPlacementNode(
	        node,
	        before,
	        parent,
	        parentFragmentInstances
	      ),
	        (node = node.sibling);
	}
	function commitHostSingletonAcquisition(finishedWork) {
	  var singleton = finishedWork.stateNode,
	    props = finishedWork.memoizedProps;
	  try {
	    for (
	      var type = finishedWork.type, attributes = singleton.attributes;
	      attributes.length;

	    )
	      singleton.removeAttributeNode(attributes[0]);
	    setInitialProperties(singleton, type, props);
	    singleton[internalInstanceKey] = finishedWork;
	    singleton[internalPropsKey] = props;
	  } catch (error) {
	    captureCommitPhaseError(finishedWork, finishedWork.return, error);
	  }
	}
	var shouldStartViewTransition = false,
	  appearingViewTransitions = null;
	function trackEnterViewTransitions(placement) {
	  if (30 === placement.tag || 0 !== (placement.subtreeFlags & 33554432))
	    shouldStartViewTransition = true;
	}
	var viewTransitionCancelableChildren = null;
	function pushViewTransitionCancelableScope() {
	  var prevChildren = viewTransitionCancelableChildren;
	  viewTransitionCancelableChildren = null;
	  return prevChildren;
	}
	var viewTransitionHostInstanceIdx = 0;
	function applyViewTransitionToHostInstances(
	  fiber,
	  name,
	  className,
	  collectMeasurements,
	  stopAtNestedViewTransitions
	) {
	  viewTransitionHostInstanceIdx = 0;
	  return applyViewTransitionToHostInstancesRecursive(
	    fiber.child,
	    name,
	    className,
	    collectMeasurements,
	    stopAtNestedViewTransitions
	  );
	}
	function applyViewTransitionToHostInstancesRecursive(
	  child,
	  name,
	  className,
	  collectMeasurements,
	  stopAtNestedViewTransitions
	) {
	  for (var inViewport = false; null !== child; ) {
	    if (5 === child.tag) {
	      var instance = child.stateNode;
	      if (null !== collectMeasurements) {
	        var measurement = measureInstance(instance);
	        collectMeasurements.push(measurement);
	        measurement.view && (inViewport = true);
	      } else
	        inViewport || (measureInstance(instance).view && (inViewport = true));
	      shouldStartViewTransition = true;
	      applyViewTransitionName(
	        instance,
	        0 === viewTransitionHostInstanceIdx
	          ? name
	          : name + "_" + viewTransitionHostInstanceIdx,
	        className
	      );
	      viewTransitionHostInstanceIdx++;
	    } else if (22 !== child.tag || null === child.memoizedState)
	      (30 === child.tag && stopAtNestedViewTransitions) ||
	        (applyViewTransitionToHostInstancesRecursive(
	          child.child,
	          name,
	          className,
	          collectMeasurements,
	          stopAtNestedViewTransitions
	        ) &&
	          (inViewport = true));
	    child = child.sibling;
	  }
	  return inViewport;
	}
	function restoreViewTransitionOnHostInstances(
	  child,
	  stopAtNestedViewTransitions
	) {
	  for (; null !== child; ) {
	    if (5 === child.tag)
	      restoreViewTransitionName(child.stateNode, child.memoizedProps);
	    else if (22 !== child.tag || null === child.memoizedState)
	      (30 === child.tag && stopAtNestedViewTransitions) ||
	        restoreViewTransitionOnHostInstances(
	          child.child,
	          stopAtNestedViewTransitions
	        );
	    child = child.sibling;
	  }
	}
	function commitAppearingPairViewTransitions(placement) {
	  if (0 !== (placement.subtreeFlags & 18874368))
	    for (placement = placement.child; null !== placement; ) {
	      if (22 !== placement.tag || null === placement.memoizedState)
	        if (
	          (commitAppearingPairViewTransitions(placement),
	          30 === placement.tag &&
	            0 !== (placement.flags & 18874368) &&
	            placement.stateNode.paired)
	        ) {
	          var props = placement.memoizedProps;
	          if (null == props.name || "auto" === props.name)
	            throw Error(formatProdErrorMessage(544));
	          var name = props.name;
	          props = getViewTransitionClassName(props.default, props.share);
	          "none" !== props &&
	            (applyViewTransitionToHostInstances(
	              placement,
	              name,
	              props,
	              null,
	              false
	            ) ||
	              restoreViewTransitionOnHostInstances(placement.child, false));
	        }
	      placement = placement.sibling;
	    }
	}
	function commitEnterViewTransitions(placement, gesture) {
	  if (30 === placement.tag) {
	    var state = placement.stateNode,
	      props = placement.memoizedProps,
	      name = getViewTransitionName(props, state),
	      className = getViewTransitionClassName(
	        props.default,
	        state.paired ? props.share : props.enter
	      );
	    "none" !== className
	      ? applyViewTransitionToHostInstances(placement, name, className, null, false)
	        ? (commitAppearingPairViewTransitions(placement),
	          state.paired ||
	            gesture ||
	            scheduleViewTransitionEvent(placement, props.onEnter))
	        : restoreViewTransitionOnHostInstances(placement.child, false)
	      : commitAppearingPairViewTransitions(placement);
	  } else if (0 !== (placement.subtreeFlags & 33554432))
	    for (placement = placement.child; null !== placement; )
	      commitEnterViewTransitions(placement, gesture),
	        (placement = placement.sibling);
	  else commitAppearingPairViewTransitions(placement);
	}
	function commitDeletedPairViewTransitions(deletion) {
	  if (
	    null !== appearingViewTransitions &&
	    0 !== appearingViewTransitions.size
	  ) {
	    var pairs = appearingViewTransitions;
	    if (0 !== (deletion.subtreeFlags & 18874368))
	      for (deletion = deletion.child; null !== deletion; ) {
	        if (22 !== deletion.tag || null === deletion.memoizedState) {
	          if (30 === deletion.tag && 0 !== (deletion.flags & 18874368)) {
	            var props = deletion.memoizedProps,
	              name = props.name;
	            if (null != name && "auto" !== name) {
	              var pair = pairs.get(name);
	              if (void 0 !== pair) {
	                var className = getViewTransitionClassName(
	                  props.default,
	                  props.share
	                );
	                "none" !== className &&
	                  (applyViewTransitionToHostInstances(
	                    deletion,
	                    name,
	                    className,
	                    null,
	                    false
	                  )
	                    ? ((className = deletion.stateNode),
	                      (pair.paired = className),
	                      (className.paired = pair),
	                      scheduleViewTransitionEvent(deletion, props.onShare))
	                    : restoreViewTransitionOnHostInstances(deletion.child, false));
	                pairs.delete(name);
	                if (0 === pairs.size) break;
	              }
	            }
	          }
	          commitDeletedPairViewTransitions(deletion);
	        }
	        deletion = deletion.sibling;
	      }
	  }
	}
	function commitExitViewTransitions(deletion) {
	  if (30 === deletion.tag) {
	    var props = deletion.memoizedProps,
	      name = getViewTransitionName(props, deletion.stateNode),
	      pair =
	        null !== appearingViewTransitions
	          ? appearingViewTransitions.get(name)
	          : void 0,
	      className = getViewTransitionClassName(
	        props.default,
	        void 0 !== pair ? props.share : props.exit
	      );
	    "none" !== className &&
	      (applyViewTransitionToHostInstances(deletion, name, className, null, false)
	        ? void 0 !== pair
	          ? ((className = deletion.stateNode),
	            (pair.paired = className),
	            (className.paired = pair),
	            appearingViewTransitions.delete(name),
	            scheduleViewTransitionEvent(deletion, props.onShare))
	          : scheduleViewTransitionEvent(deletion, props.onExit)
	        : restoreViewTransitionOnHostInstances(deletion.child, false));
	    null !== appearingViewTransitions &&
	      commitDeletedPairViewTransitions(deletion);
	  } else if (0 !== (deletion.subtreeFlags & 33554432))
	    for (deletion = deletion.child; null !== deletion; )
	      commitExitViewTransitions(deletion), (deletion = deletion.sibling);
	  else
	    null !== appearingViewTransitions &&
	      commitDeletedPairViewTransitions(deletion);
	}
	function commitNestedViewTransitions(changedParent) {
	  for (changedParent = changedParent.child; null !== changedParent; ) {
	    if (30 === changedParent.tag) {
	      var props = changedParent.memoizedProps,
	        name = getViewTransitionName(props, changedParent.stateNode);
	      props = getViewTransitionClassName(props.default, props.update);
	      changedParent.flags &= -5;
	      "none" !== props &&
	        applyViewTransitionToHostInstances(
	          changedParent,
	          name,
	          props,
	          (changedParent.memoizedState = []),
	          false
	        );
	    } else
	      0 !== (changedParent.subtreeFlags & 33554432) &&
	        commitNestedViewTransitions(changedParent);
	    changedParent = changedParent.sibling;
	  }
	}
	function restorePairedViewTransitions(parent) {
	  if (0 !== (parent.subtreeFlags & 18874368))
	    for (parent = parent.child; null !== parent; ) {
	      if (22 !== parent.tag || null === parent.memoizedState) {
	        if (30 === parent.tag && 0 !== (parent.flags & 18874368)) {
	          var instance = parent.stateNode;
	          null !== instance.paired &&
	            ((instance.paired = null),
	            restoreViewTransitionOnHostInstances(parent.child, false));
	        }
	        restorePairedViewTransitions(parent);
	      }
	      parent = parent.sibling;
	    }
	}
	function restoreEnterOrExitViewTransitions(fiber) {
	  if (30 === fiber.tag)
	    (fiber.stateNode.paired = null),
	      restoreViewTransitionOnHostInstances(fiber.child, false),
	      restorePairedViewTransitions(fiber);
	  else if (0 !== (fiber.subtreeFlags & 33554432))
	    for (fiber = fiber.child; null !== fiber; )
	      restoreEnterOrExitViewTransitions(fiber), (fiber = fiber.sibling);
	  else restorePairedViewTransitions(fiber);
	}
	function restoreNestedViewTransitions(changedParent) {
	  for (changedParent = changedParent.child; null !== changedParent; )
	    30 === changedParent.tag
	      ? restoreViewTransitionOnHostInstances(changedParent.child, false)
	      : 0 !== (changedParent.subtreeFlags & 33554432) &&
	        restoreNestedViewTransitions(changedParent),
	      (changedParent = changedParent.sibling);
	}
	function measureViewTransitionHostInstancesRecursive(
	  parentViewTransition,
	  child,
	  newName,
	  oldName,
	  className,
	  previousMeasurements,
	  stopAtNestedViewTransitions
	) {
	  for (var inViewport = false; null !== child; ) {
	    if (5 === child.tag) {
	      var instance = child.stateNode;
	      if (
	        null !== previousMeasurements &&
	        viewTransitionHostInstanceIdx < previousMeasurements.length
	      ) {
	        var previousMeasurement =
	            previousMeasurements[viewTransitionHostInstanceIdx],
	          nextMeasurement = measureInstance(instance);
	        if (previousMeasurement.view || nextMeasurement.view) inViewport = true;
	        var JSCompiler_temp;
	        if ((JSCompiler_temp = 0 === (parentViewTransition.flags & 4)))
	          if (nextMeasurement.clip) JSCompiler_temp = true;
	          else {
	            JSCompiler_temp = previousMeasurement.rect;
	            var newRect = nextMeasurement.rect;
	            JSCompiler_temp =
	              JSCompiler_temp.y !== newRect.y ||
	              JSCompiler_temp.x !== newRect.x ||
	              JSCompiler_temp.height !== newRect.height ||
	              JSCompiler_temp.width !== newRect.width;
	          }
	        JSCompiler_temp && (parentViewTransition.flags |= 4);
	        nextMeasurement.abs
	          ? (nextMeasurement = !previousMeasurement.abs)
	          : ((previousMeasurement = previousMeasurement.rect),
	            (nextMeasurement = nextMeasurement.rect),
	            (nextMeasurement =
	              previousMeasurement.height !== nextMeasurement.height ||
	              previousMeasurement.width !== nextMeasurement.width));
	        nextMeasurement && (parentViewTransition.flags |= 32);
	      } else parentViewTransition.flags |= 32;
	      0 !== (parentViewTransition.flags & 4) &&
	        applyViewTransitionName(
	          instance,
	          0 === viewTransitionHostInstanceIdx
	            ? newName
	            : newName + "_" + viewTransitionHostInstanceIdx,
	          className
	        );
	      (inViewport && 0 !== (parentViewTransition.flags & 4)) ||
	        (null === viewTransitionCancelableChildren &&
	          (viewTransitionCancelableChildren = []),
	        viewTransitionCancelableChildren.push(
	          instance,
	          0 === viewTransitionHostInstanceIdx
	            ? oldName
	            : oldName + "_" + viewTransitionHostInstanceIdx,
	          child.memoizedProps
	        ));
	      viewTransitionHostInstanceIdx++;
	    } else if (22 !== child.tag || null === child.memoizedState)
	      30 === child.tag && stopAtNestedViewTransitions
	        ? (parentViewTransition.flags |= child.flags & 32)
	        : measureViewTransitionHostInstancesRecursive(
	            parentViewTransition,
	            child.child,
	            newName,
	            oldName,
	            className,
	            previousMeasurements,
	            stopAtNestedViewTransitions
	          ) && (inViewport = true);
	    child = child.sibling;
	  }
	  return inViewport;
	}
	function measureNestedViewTransitions(changedParent, gesture) {
	  for (changedParent = changedParent.child; null !== changedParent; ) {
	    if (30 === changedParent.tag) {
	      var props = changedParent.memoizedProps,
	        state = changedParent.stateNode,
	        name = getViewTransitionName(props, state),
	        className = getViewTransitionClassName(props.default, props.update);
	      var previousMeasurements; (previousMeasurements = changedParent.memoizedState),
	          (changedParent.memoizedState = null);
	      state = changedParent;
	      var child = changedParent.child;
	      viewTransitionHostInstanceIdx = 0;
	      name = measureViewTransitionHostInstancesRecursive(
	        state,
	        child,
	        name,
	        name,
	        className,
	        previousMeasurements,
	        false
	      );
	      0 !== (changedParent.flags & 4) &&
	        name &&
	        (scheduleViewTransitionEvent(changedParent, props.onUpdate));
	    } else
	      0 !== (changedParent.subtreeFlags & 33554432) &&
	        measureNestedViewTransitions(changedParent);
	    changedParent = changedParent.sibling;
	  }
	}
	var offscreenSubtreeIsHidden = false,
	  offscreenSubtreeWasHidden = false,
	  offscreenDirectParentIsHidden = false,
	  needsFormReset = false,
	  PossiblyWeakSet = "function" === typeof WeakSet ? WeakSet : Set,
	  nextEffect = null,
	  viewTransitionContextChanged = false,
	  inUpdateViewTransition = false,
	  rootViewTransitionAffected = false,
	  rootViewTransitionNameCanceled = false;
	function commitBeforeMutationEffects(root, firstChild, committedLanes) {
	  root = root.containerInfo;
	  eventsEnabled = _enabled;
	  root = getActiveElementDeep(root);
	  if (hasSelectionCapabilities(root)) {
	    if ("selectionStart" in root)
	      var JSCompiler_temp = {
	        start: root.selectionStart,
	        end: root.selectionEnd
	      };
	    else
	      a: {
	        JSCompiler_temp =
	          ((JSCompiler_temp = root.ownerDocument) &&
	            JSCompiler_temp.defaultView) ||
	          window;
	        var selection =
	          JSCompiler_temp.getSelection && JSCompiler_temp.getSelection();
	        if (selection && 0 !== selection.rangeCount) {
	          JSCompiler_temp = selection.anchorNode;
	          var anchorOffset = selection.anchorOffset,
	            focusNode = selection.focusNode;
	          selection = selection.focusOffset;
	          try {
	            JSCompiler_temp.nodeType, focusNode.nodeType;
	          } catch (e$21) {
	            JSCompiler_temp = null;
	            break a;
	          }
	          var length = 0,
	            start = -1,
	            end = -1,
	            indexWithinAnchor = 0,
	            indexWithinFocus = 0,
	            node = root,
	            parentNode = null;
	          b: for (;;) {
	            for (var next; ; ) {
	              node !== JSCompiler_temp ||
	                (0 !== anchorOffset && 3 !== node.nodeType) ||
	                (start = length + anchorOffset);
	              node !== focusNode ||
	                (0 !== selection && 3 !== node.nodeType) ||
	                (end = length + selection);
	              3 === node.nodeType && (length += node.nodeValue.length);
	              if (null === (next = node.firstChild)) break;
	              parentNode = node;
	              node = next;
	            }
	            for (;;) {
	              if (node === root) break b;
	              parentNode === JSCompiler_temp &&
	                ++indexWithinAnchor === anchorOffset &&
	                (start = length);
	              parentNode === focusNode &&
	                ++indexWithinFocus === selection &&
	                (end = length);
	              if (null !== (next = node.nextSibling)) break;
	              node = parentNode;
	              parentNode = node.parentNode;
	            }
	            node = next;
	          }
	          JSCompiler_temp =
	            -1 === start || -1 === end ? null : { start: start, end: end };
	        } else JSCompiler_temp = null;
	      }
	    JSCompiler_temp = JSCompiler_temp || { start: 0, end: 0 };
	  } else JSCompiler_temp = null;
	  selectionInformation = { focusedElem: root, selectionRange: JSCompiler_temp };
	  _enabled = false;
	  committedLanes = (committedLanes & 335544064) === committedLanes;
	  nextEffect = firstChild;
	  for (firstChild = committedLanes ? 9270 : 1024; null !== nextEffect; ) {
	    root = nextEffect;
	    if (
	      committedLanes &&
	      ((JSCompiler_temp = root.deletions), null !== JSCompiler_temp)
	    )
	      for (
	        anchorOffset = 0;
	        anchorOffset < JSCompiler_temp.length;
	        anchorOffset++
	      )
	        committedLanes &&
	          commitExitViewTransitions(JSCompiler_temp[anchorOffset]);
	    if (null === root.alternate && 0 !== (root.flags & 2))
	      committedLanes && trackEnterViewTransitions(root),
	        commitBeforeMutationEffects_complete(committedLanes);
	    else {
	      if (22 === root.tag)
	        if (((JSCompiler_temp = root.alternate), null !== root.memoizedState)) {
	          null !== JSCompiler_temp &&
	            null === JSCompiler_temp.memoizedState &&
	            committedLanes &&
	            commitExitViewTransitions(JSCompiler_temp);
	          commitBeforeMutationEffects_complete(committedLanes);
	          continue;
	        } else if (
	          null !== JSCompiler_temp &&
	          null !== JSCompiler_temp.memoizedState
	        ) {
	          committedLanes && trackEnterViewTransitions(root);
	          commitBeforeMutationEffects_complete(committedLanes);
	          continue;
	        }
	      JSCompiler_temp = root.child;
	      0 !== (root.subtreeFlags & firstChild) && null !== JSCompiler_temp
	        ? ((JSCompiler_temp.return = root), (nextEffect = JSCompiler_temp))
	        : (committedLanes && commitNestedViewTransitions(root),
	          commitBeforeMutationEffects_complete(committedLanes));
	    }
	  }
	  appearingViewTransitions = null;
	}
	function commitBeforeMutationEffects_complete(
	  isViewTransitionEligible$jscomp$0
	) {
	  for (; null !== nextEffect; ) {
	    var fiber = nextEffect,
	      isViewTransitionEligible = isViewTransitionEligible$jscomp$0,
	      current = fiber.alternate,
	      flags = fiber.flags;
	    switch (fiber.tag) {
	      case 0:
	      case 11:
	      case 15:
	        break;
	      case 1:
	        if (0 !== (flags & 1024) && null !== current) {
	          isViewTransitionEligible = void 0;
	          flags = current.memoizedProps;
	          current = current.memoizedState;
	          var instance = fiber.stateNode;
	          try {
	            var resolvedPrevProps = resolveClassComponentProps(
	              fiber.type,
	              flags
	            );
	            isViewTransitionEligible = instance.getSnapshotBeforeUpdate(
	              resolvedPrevProps,
	              current
	            );
	            instance.__reactInternalSnapshotBeforeUpdate =
	              isViewTransitionEligible;
	          } catch (error) {
	            captureCommitPhaseError(fiber, fiber.return, error);
	          }
	        }
	        break;
	      case 3:
	        if (0 !== (flags & 1024))
	          if (
	            ((current = fiber.stateNode.containerInfo),
	            (isViewTransitionEligible = current.nodeType),
	            9 === isViewTransitionEligible)
	          )
	            clearContainerSparingly(current);
	          else if (1 === isViewTransitionEligible)
	            switch (current.nodeName) {
	              case "HEAD":
	              case "HTML":
	              case "BODY":
	                clearContainerSparingly(current);
	                break;
	              default:
	                current.textContent = "";
	            }
	        break;
	      case 5:
	      case 26:
	      case 27:
	      case 6:
	      case 4:
	      case 17:
	        break;
	      case 30:
	        isViewTransitionEligible &&
	          null !== current &&
	          ((isViewTransitionEligible = getViewTransitionName(
	            current.memoizedProps,
	            current.stateNode
	          )),
	          (flags = fiber.memoizedProps),
	          (flags = getViewTransitionClassName(flags.default, flags.update)),
	          "none" !== flags &&
	            applyViewTransitionToHostInstances(
	              current,
	              isViewTransitionEligible,
	              flags,
	              (current.memoizedState = []),
	              true
	            ));
	        break;
	      default:
	        if (0 !== (flags & 1024)) throw Error(formatProdErrorMessage(163));
	    }
	    current = fiber.sibling;
	    if (null !== current) {
	      current.return = fiber.return;
	      nextEffect = current;
	      break;
	    }
	    nextEffect = fiber.return;
	  }
	}
	function commitLayoutEffectOnFiber(finishedRoot, current, finishedWork) {
	  var flags = finishedWork.flags;
	  switch (finishedWork.tag) {
	    case 0:
	    case 11:
	    case 15:
	      recursivelyTraverseLayoutEffects(finishedRoot, finishedWork);
	      flags & 4 && commitHookEffectListMount(5, finishedWork);
	      break;
	    case 1:
	      recursivelyTraverseLayoutEffects(finishedRoot, finishedWork);
	      if (flags & 4)
	        if (((finishedRoot = finishedWork.stateNode), null === current))
	          try {
	            finishedRoot.componentDidMount();
	          } catch (error) {
	            captureCommitPhaseError(finishedWork, finishedWork.return, error);
	          }
	        else {
	          var prevProps = resolveClassComponentProps(
	            finishedWork.type,
	            current.memoizedProps
	          );
	          current = current.memoizedState;
	          try {
	            finishedRoot.componentDidUpdate(
	              prevProps,
	              current,
	              finishedRoot.__reactInternalSnapshotBeforeUpdate
	            );
	          } catch (error$146) {
	            captureCommitPhaseError(
	              finishedWork,
	              finishedWork.return,
	              error$146
	            );
	          }
	        }
	      flags & 64 && commitClassCallbacks(finishedWork);
	      flags & 512 && safelyAttachRef(finishedWork, finishedWork.return);
	      break;
	    case 3:
	      recursivelyTraverseLayoutEffects(finishedRoot, finishedWork);
	      if (
	        flags & 64 &&
	        ((finishedRoot = finishedWork.updateQueue), null !== finishedRoot)
	      ) {
	        current = null;
	        if (null !== finishedWork.child)
	          switch (finishedWork.child.tag) {
	            case 27:
	            case 5:
	              current = finishedWork.child.stateNode;
	              break;
	            case 1:
	              current = finishedWork.child.stateNode;
	          }
	        try {
	          commitCallbacks(finishedRoot, current);
	        } catch (error) {
	          captureCommitPhaseError(finishedWork, finishedWork.return, error);
	        }
	      }
	      break;
	    case 27:
	      null === current &&
	        flags & 4 &&
	        commitHostSingletonAcquisition(finishedWork);
	    case 26:
	    case 5:
	      recursivelyTraverseLayoutEffects(finishedRoot, finishedWork);
	      null === current && flags & 4 && commitHostMount(finishedWork);
	      flags & 512 && safelyAttachRef(finishedWork, finishedWork.return);
	      break;
	    case 12:
	      recursivelyTraverseLayoutEffects(finishedRoot, finishedWork);
	      break;
	    case 31:
	      recursivelyTraverseLayoutEffects(finishedRoot, finishedWork);
	      flags & 4 && commitActivityHydrationCallbacks(finishedRoot, finishedWork);
	      break;
	    case 13:
	      recursivelyTraverseLayoutEffects(finishedRoot, finishedWork);
	      flags & 4 && commitSuspenseHydrationCallbacks(finishedRoot, finishedWork);
	      flags & 64 &&
	        ((finishedRoot = finishedWork.memoizedState),
	        null !== finishedRoot &&
	          ((finishedRoot = finishedRoot.dehydrated),
	          null !== finishedRoot &&
	            ((finishedWork = retryDehydratedSuspenseBoundary.bind(
	              null,
	              finishedWork
	            )),
	            registerSuspenseInstanceRetry(finishedRoot, finishedWork))));
	      break;
	    case 22:
	      flags = null !== finishedWork.memoizedState || offscreenSubtreeIsHidden;
	      if (!flags) {
	        var newOffscreenSubtreeWasHidden =
	          (null !== current && null !== current.memoizedState) ||
	          offscreenSubtreeWasHidden;
	        current = offscreenSubtreeIsHidden;
	        prevProps = offscreenSubtreeWasHidden;
	        offscreenSubtreeIsHidden = flags;
	        (offscreenSubtreeWasHidden = newOffscreenSubtreeWasHidden) && !prevProps
	          ? ((flags = 2),
	            0 !== (finishedWork.subtreeFlags & 8772) && (flags |= 1),
	            recursivelyTraverseReappearLayoutEffects(
	              finishedRoot,
	              finishedWork,
	              flags
	            ))
	          : recursivelyTraverseLayoutEffects(finishedRoot, finishedWork);
	        offscreenSubtreeIsHidden = current;
	        offscreenSubtreeWasHidden = prevProps;
	      }
	      break;
	    case 30:
	      recursivelyTraverseLayoutEffects(finishedRoot, finishedWork);
	      flags & 512 && safelyAttachRef(finishedWork, finishedWork.return);
	      break;
	    case 7:
	      flags & 512 && safelyAttachRef(finishedWork, finishedWork.return);
	    default:
	      recursivelyTraverseLayoutEffects(finishedRoot, finishedWork);
	  }
	}
	function hideOrUnhideAllChildren(parentFiber, isHidden) {
	  for (parentFiber = parentFiber.child; null !== parentFiber; )
	    hideOrUnhideAllChildrenOnFiber(parentFiber, isHidden),
	      (parentFiber = parentFiber.sibling);
	}
	function hideOrUnhideAllChildrenOnFiber(fiber, isHidden) {
	  switch (fiber.tag) {
	    case 5:
	    case 26:
	      try {
	        var instance = fiber.stateNode;
	        if (isHidden) {
	          var style = instance.style;
	          "function" === typeof style.setProperty
	            ? style.setProperty("display", "none", "important")
	            : (style.display = "none");
	        } else {
	          var instance$jscomp$0 = fiber.stateNode,
	            styleProp = fiber.memoizedProps.style,
	            display =
	              void 0 !== styleProp &&
	              null !== styleProp &&
	              styleProp.hasOwnProperty("display")
	                ? styleProp.display
	                : null;
	          instance$jscomp$0.style.display =
	            null == display || "boolean" === typeof display
	              ? ""
	              : ("" + display).trim();
	        }
	      } catch (error) {
	        captureCommitPhaseError(fiber, fiber.return, error);
	      }
	      hideOrUnhideNearestPortals(fiber, isHidden);
	      break;
	    case 6:
	      try {
	        (fiber.stateNode.nodeValue = isHidden ? "" : fiber.memoizedProps),
	          (viewTransitionMutationContext = !0);
	      } catch (error) {
	        captureCommitPhaseError(fiber, fiber.return, error);
	      }
	      break;
	    case 18:
	      try {
	        var instance$jscomp$1 = fiber.stateNode;
	        isHidden
	          ? hideOrUnhideDehydratedBoundary(instance$jscomp$1, !0)
	          : hideOrUnhideDehydratedBoundary(fiber.stateNode, !1);
	      } catch (error) {
	        captureCommitPhaseError(fiber, fiber.return, error);
	      }
	      break;
	    case 22:
	    case 23:
	      null === fiber.memoizedState && hideOrUnhideAllChildren(fiber, isHidden);
	      break;
	    default:
	      hideOrUnhideAllChildren(fiber, isHidden);
	  }
	}
	function hideOrUnhideNearestPortals(parentFiber, isHidden$jscomp$0) {
	  if (parentFiber.subtreeFlags & 67108864)
	    for (parentFiber = parentFiber.child; null !== parentFiber; ) {
	      a: {
	        var fiber = parentFiber,
	          isHidden = isHidden$jscomp$0;
	        switch (fiber.tag) {
	          case 4:
	            hideOrUnhideAllChildrenOnFiber(fiber, isHidden);
	            break a;
	          case 22:
	            null === fiber.memoizedState &&
	              hideOrUnhideNearestPortals(fiber, isHidden);
	            break a;
	          default:
	            hideOrUnhideNearestPortals(fiber, isHidden);
	        }
	      }
	      parentFiber = parentFiber.sibling;
	    }
	}
	function detachFiberAfterEffects(fiber) {
	  var alternate = fiber.alternate;
	  null !== alternate &&
	    ((fiber.alternate = null), detachFiberAfterEffects(alternate));
	  fiber.child = null;
	  fiber.deletions = null;
	  fiber.sibling = null;
	  5 === fiber.tag &&
	    ((alternate = fiber.stateNode),
	    null !== alternate && detachDeletedInstance(alternate));
	  fiber.stateNode = null;
	  fiber.return = null;
	  fiber.dependencies = null;
	  fiber.memoizedProps = null;
	  fiber.memoizedState = null;
	  fiber.pendingProps = null;
	  fiber.stateNode = null;
	  fiber.updateQueue = null;
	}
	var hostParent = null,
	  hostParentIsContainer = false;
	function recursivelyTraverseDeletionEffects(
	  finishedRoot,
	  nearestMountedAncestor,
	  parent
	) {
	  for (parent = parent.child; null !== parent; )
	    commitDeletionEffectsOnFiber(finishedRoot, nearestMountedAncestor, parent),
	      (parent = parent.sibling);
	}
	function commitDeletionEffectsOnFiber(
	  finishedRoot,
	  nearestMountedAncestor,
	  deletedFiber
	) {
	  if (injectedHook && "function" === typeof injectedHook.onCommitFiberUnmount)
	    try {
	      injectedHook.onCommitFiberUnmount(rendererID, deletedFiber);
	    } catch (err) {}
	  switch (deletedFiber.tag) {
	    case 26:
	      offscreenSubtreeWasHidden ||
	        safelyDetachRef(deletedFiber, nearestMountedAncestor);
	      recursivelyTraverseDeletionEffects(
	        finishedRoot,
	        nearestMountedAncestor,
	        deletedFiber
	      );
	      deletedFiber.memoizedState
	        ? deletedFiber.memoizedState.count--
	        : deletedFiber.stateNode &&
	          !offscreenSubtreeWasHidden &&
	          ((deletedFiber = deletedFiber.stateNode),
	          deletedFiber.parentNode.removeChild(deletedFiber));
	      break;
	    case 27:
	      offscreenSubtreeWasHidden ||
	        safelyDetachRef(deletedFiber, nearestMountedAncestor);
	      commitFragmentInstanceDeletionEffects(deletedFiber);
	      var prevHostParent = hostParent,
	        prevHostParentIsContainer = hostParentIsContainer;
	      isSingletonScope(deletedFiber.type) &&
	        ((hostParent = deletedFiber.stateNode), (hostParentIsContainer = false));
	      recursivelyTraverseDeletionEffects(
	        finishedRoot,
	        nearestMountedAncestor,
	        deletedFiber
	      );
	      releaseSingletonInstance(
	        deletedFiber.stateNode,
	        deletedFiber.type,
	        deletedFiber.memoizedProps
	      );
	      hostParent = prevHostParent;
	      hostParentIsContainer = prevHostParentIsContainer;
	      break;
	    case 5:
	      offscreenSubtreeWasHidden ||
	        safelyDetachRef(deletedFiber, nearestMountedAncestor),
	        commitFragmentInstanceDeletionEffects(deletedFiber);
	    case 6:
	      6 === deletedFiber.tag &&
	        commitFragmentInstanceDeletionEffects(deletedFiber);
	      prevHostParent = hostParent;
	      prevHostParentIsContainer = hostParentIsContainer;
	      hostParent = null;
	      recursivelyTraverseDeletionEffects(
	        finishedRoot,
	        nearestMountedAncestor,
	        deletedFiber
	      );
	      hostParent = prevHostParent;
	      hostParentIsContainer = prevHostParentIsContainer;
	      if (null !== hostParent)
	        if (hostParentIsContainer)
	          try {
	            (9 === hostParent.nodeType
	              ? hostParent.body
	              : "HTML" === hostParent.nodeName
	                ? hostParent.ownerDocument.body
	                : hostParent
	            ).removeChild(deletedFiber.stateNode),
	              (viewTransitionMutationContext = !0);
	          } catch (error) {
	            captureCommitPhaseError(
	              deletedFiber,
	              nearestMountedAncestor,
	              error
	            );
	          }
	        else
	          try {
	            hostParent.removeChild(deletedFiber.stateNode),
	              (viewTransitionMutationContext = !0);
	          } catch (error) {
	            captureCommitPhaseError(
	              deletedFiber,
	              nearestMountedAncestor,
	              error
	            );
	          }
	      break;
	    case 18:
	      null !== hostParent &&
	        (hostParentIsContainer
	          ? ((finishedRoot = hostParent),
	            clearHydrationBoundary(
	              9 === finishedRoot.nodeType
	                ? finishedRoot.body
	                : "HTML" === finishedRoot.nodeName
	                  ? finishedRoot.ownerDocument.body
	                  : finishedRoot,
	              deletedFiber.stateNode
	            ),
	            retryIfBlockedOn(finishedRoot))
	          : clearHydrationBoundary(hostParent, deletedFiber.stateNode));
	      break;
	    case 4:
	      prevHostParent = hostParent;
	      prevHostParentIsContainer = hostParentIsContainer;
	      hostParent = deletedFiber.stateNode.containerInfo;
	      hostParentIsContainer = true;
	      recursivelyTraverseDeletionEffects(
	        finishedRoot,
	        nearestMountedAncestor,
	        deletedFiber
	      );
	      hostParent = prevHostParent;
	      hostParentIsContainer = prevHostParentIsContainer;
	      break;
	    case 0:
	    case 11:
	    case 14:
	    case 15:
	      commitHookEffectListUnmount(2, deletedFiber, nearestMountedAncestor);
	      offscreenSubtreeWasHidden ||
	        commitHookEffectListUnmount(4, deletedFiber, nearestMountedAncestor);
	      recursivelyTraverseDeletionEffects(
	        finishedRoot,
	        nearestMountedAncestor,
	        deletedFiber
	      );
	      break;
	    case 1:
	      offscreenSubtreeWasHidden ||
	        (safelyDetachRef(deletedFiber, nearestMountedAncestor),
	        (prevHostParent = deletedFiber.stateNode),
	        "function" === typeof prevHostParent.componentWillUnmount &&
	          safelyCallComponentWillUnmount(
	            deletedFiber,
	            nearestMountedAncestor,
	            prevHostParent
	          ));
	      recursivelyTraverseDeletionEffects(
	        finishedRoot,
	        nearestMountedAncestor,
	        deletedFiber
	      );
	      break;
	    case 21:
	      recursivelyTraverseDeletionEffects(
	        finishedRoot,
	        nearestMountedAncestor,
	        deletedFiber
	      );
	      break;
	    case 22:
	      offscreenSubtreeWasHidden =
	        (prevHostParent = offscreenSubtreeWasHidden) ||
	        null !== deletedFiber.memoizedState;
	      recursivelyTraverseDeletionEffects(
	        finishedRoot,
	        nearestMountedAncestor,
	        deletedFiber
	      );
	      offscreenSubtreeWasHidden = prevHostParent;
	      break;
	    case 30:
	      safelyDetachRef(deletedFiber, nearestMountedAncestor);
	      recursivelyTraverseDeletionEffects(
	        finishedRoot,
	        nearestMountedAncestor,
	        deletedFiber
	      );
	      break;
	    case 7:
	      offscreenSubtreeWasHidden ||
	        safelyDetachRef(deletedFiber, nearestMountedAncestor);
	      recursivelyTraverseDeletionEffects(
	        finishedRoot,
	        nearestMountedAncestor,
	        deletedFiber
	      );
	      break;
	    default:
	      recursivelyTraverseDeletionEffects(
	        finishedRoot,
	        nearestMountedAncestor,
	        deletedFiber
	      );
	  }
	}
	function commitActivityHydrationCallbacks(finishedRoot, finishedWork) {
	  if (
	    null === finishedWork.memoizedState &&
	    ((finishedRoot = finishedWork.alternate),
	    null !== finishedRoot &&
	      ((finishedRoot = finishedRoot.memoizedState), null !== finishedRoot))
	  ) {
	    finishedRoot = finishedRoot.dehydrated;
	    try {
	      retryIfBlockedOn(finishedRoot);
	    } catch (error) {
	      captureCommitPhaseError(finishedWork, finishedWork.return, error);
	    }
	  }
	}
	function commitSuspenseHydrationCallbacks(finishedRoot, finishedWork) {
	  if (
	    null === finishedWork.memoizedState &&
	    ((finishedRoot = finishedWork.alternate),
	    null !== finishedRoot &&
	      ((finishedRoot = finishedRoot.memoizedState),
	      null !== finishedRoot &&
	        ((finishedRoot = finishedRoot.dehydrated), null !== finishedRoot)))
	  )
	    try {
	      retryIfBlockedOn(finishedRoot);
	    } catch (error) {
	      captureCommitPhaseError(finishedWork, finishedWork.return, error);
	    }
	}
	function getRetryCache(finishedWork) {
	  switch (finishedWork.tag) {
	    case 31:
	    case 13:
	    case 19:
	      var retryCache = finishedWork.stateNode;
	      null === retryCache &&
	        (retryCache = finishedWork.stateNode = new PossiblyWeakSet());
	      return retryCache;
	    case 22:
	      return (
	        (finishedWork = finishedWork.stateNode),
	        (retryCache = finishedWork._retryCache),
	        null === retryCache &&
	          (retryCache = finishedWork._retryCache = new PossiblyWeakSet()),
	        retryCache
	      );
	    default:
	      throw Error(formatProdErrorMessage(435, finishedWork.tag));
	  }
	}
	function attachSuspenseRetryListeners(finishedWork, wakeables) {
	  var retryCache = getRetryCache(finishedWork);
	  wakeables.forEach(function (wakeable) {
	    if (!retryCache.has(wakeable)) {
	      retryCache.add(wakeable);
	      var retry = resolveRetryWakeable.bind(null, finishedWork, wakeable);
	      wakeable.then(retry, retry);
	    }
	  });
	}
	function recursivelyTraverseMutationEffects(root$jscomp$0, parentFiber, lanes) {
	  var deletions = parentFiber.deletions;
	  if (null !== deletions)
	    for (var i = 0; i < deletions.length; i++) {
	      var childToDelete = deletions[i],
	        root = root$jscomp$0,
	        returnFiber = parentFiber,
	        parent = returnFiber;
	      a: for (; null !== parent; ) {
	        switch (parent.tag) {
	          case 27:
	            if (isSingletonScope(parent.type)) {
	              hostParent = parent.stateNode;
	              hostParentIsContainer = false;
	              break a;
	            }
	            break;
	          case 5:
	            hostParent = parent.stateNode;
	            hostParentIsContainer = false;
	            break a;
	          case 3:
	          case 4:
	            hostParent = parent.stateNode.containerInfo;
	            hostParentIsContainer = true;
	            break a;
	        }
	        parent = parent.return;
	      }
	      if (null === hostParent) throw Error(formatProdErrorMessage(160));
	      commitDeletionEffectsOnFiber(root, returnFiber, childToDelete);
	      hostParent = null;
	      hostParentIsContainer = false;
	      root = childToDelete.alternate;
	      null !== root && (root.return = null);
	      childToDelete.return = null;
	    }
	  if (parentFiber.subtreeFlags & 13886)
	    for (parentFiber = parentFiber.child; null !== parentFiber; )
	      commitMutationEffectsOnFiber(parentFiber, root$jscomp$0, lanes),
	        (parentFiber = parentFiber.sibling);
	}
	var currentHoistableRoot = null;
	function commitMutationEffectsOnFiber(finishedWork, root, lanes) {
	  var current = finishedWork.alternate,
	    flags = finishedWork.flags;
	  switch (finishedWork.tag) {
	    case 0:
	    case 11:
	    case 14:
	    case 15:
	      if (
	        flags & 4 &&
	        ((current = finishedWork.updateQueue),
	        (current = null !== current ? current.events : null),
	        null !== current)
	      )
	        for (var ii = 0; ii < current.length; ii++) {
	          var _eventPayloads$ii2 = current[ii];
	          _eventPayloads$ii2.ref.impl = _eventPayloads$ii2.nextImpl;
	        }
	      recursivelyTraverseMutationEffects(root, finishedWork, lanes);
	      commitReconciliationEffects(finishedWork);
	      flags & 4 &&
	        (commitHookEffectListUnmount(3, finishedWork, finishedWork.return),
	        commitHookEffectListMount(3, finishedWork),
	        commitHookEffectListUnmount(5, finishedWork, finishedWork.return));
	      break;
	    case 1:
	      recursivelyTraverseMutationEffects(root, finishedWork, lanes);
	      commitReconciliationEffects(finishedWork);
	      flags & 512 &&
	        (offscreenSubtreeWasHidden ||
	          null === current ||
	          safelyDetachRef(current, current.return));
	      flags & 64 &&
	        offscreenSubtreeIsHidden &&
	        ((finishedWork = finishedWork.updateQueue),
	        null !== finishedWork &&
	          ((root = finishedWork.callbacks),
	          null !== root &&
	            ((lanes = finishedWork.shared.hiddenCallbacks),
	            (finishedWork.shared.hiddenCallbacks =
	              null === lanes ? root : lanes.concat(root)))));
	      break;
	    case 26:
	      ii = currentHoistableRoot;
	      recursivelyTraverseMutationEffects(root, finishedWork, lanes);
	      commitReconciliationEffects(finishedWork);
	      flags & 512 &&
	        (offscreenSubtreeWasHidden ||
	          null === current ||
	          safelyDetachRef(current, current.return));
	      if (flags & 4)
	        if (
	          ((flags = null !== current ? current.memoizedState : null),
	          (lanes = finishedWork.memoizedState),
	          null === current)
	        )
	          if (null === lanes)
	            if (null === finishedWork.stateNode)
	              if (offscreenSubtreeIsHidden)
	                finishedWork.stateNode = createHoistableInstance(
	                  finishedWork.type,
	                  finishedWork.memoizedProps,
	                  root.containerInfo,
	                  finishedWork
	                );
	              else {
	                a: {
	                  root = finishedWork.type;
	                  lanes = finishedWork.memoizedProps;
	                  flags = ii.ownerDocument || ii;
	                  b: switch (root) {
	                    case "title":
	                      current = flags.getElementsByTagName("title")[0];
	                      if (
	                        !current ||
	                        current[internalHoistableMarker] ||
	                        current[internalInstanceKey] ||
	                        "http://www.w3.org/2000/svg" === current.namespaceURI ||
	                        current.hasAttribute("itemprop")
	                      )
	                        (current = flags.createElement(root)),
	                          flags.head.insertBefore(
	                            current,
	                            flags.querySelector("head > title")
	                          );
	                      setInitialProperties(current, root, lanes);
	                      current[internalInstanceKey] = finishedWork;
	                      markNodeAsHoistable(current);
	                      root = current;
	                      break a;
	                    case "link":
	                      if (
	                        (ii = getHydratableHoistableCache(
	                          "link",
	                          "href",
	                          flags
	                        ).get(root + (lanes.href || "")))
	                      )
	                        for (
	                          _eventPayloads$ii2 = 0;
	                          _eventPayloads$ii2 < ii.length;
	                          _eventPayloads$ii2++
	                        )
	                          if (
	                            ((current = ii[_eventPayloads$ii2]),
	                            current.getAttribute("href") ===
	                              (null == lanes.href || "" === lanes.href
	                                ? null
	                                : lanes.href) &&
	                              current.getAttribute("rel") ===
	                                (null == lanes.rel ? null : lanes.rel) &&
	                              current.getAttribute("title") ===
	                                (null == lanes.title ? null : lanes.title) &&
	                              current.getAttribute("crossorigin") ===
	                                (null == lanes.crossOrigin
	                                  ? null
	                                  : lanes.crossOrigin))
	                          ) {
	                            ii.splice(_eventPayloads$ii2, 1);
	                            break b;
	                          }
	                      current = flags.createElement(root);
	                      setInitialProperties(current, root, lanes);
	                      flags.head.appendChild(current);
	                      break;
	                    case "meta":
	                      if (
	                        (ii = getHydratableHoistableCache(
	                          "meta",
	                          "content",
	                          flags
	                        ).get(root + (lanes.content || "")))
	                      )
	                        for (
	                          _eventPayloads$ii2 = 0;
	                          _eventPayloads$ii2 < ii.length;
	                          _eventPayloads$ii2++
	                        )
	                          if (
	                            ((current = ii[_eventPayloads$ii2]),
	                            current.getAttribute("content") ===
	                              (null == lanes.content
	                                ? null
	                                : "" + lanes.content) &&
	                              current.getAttribute("name") ===
	                                (null == lanes.name ? null : lanes.name) &&
	                              current.getAttribute("property") ===
	                                (null == lanes.property
	                                  ? null
	                                  : lanes.property) &&
	                              current.getAttribute("http-equiv") ===
	                                (null == lanes.httpEquiv
	                                  ? null
	                                  : lanes.httpEquiv) &&
	                              current.getAttribute("charset") ===
	                                (null == lanes.charSet ? null : lanes.charSet))
	                          ) {
	                            ii.splice(_eventPayloads$ii2, 1);
	                            break b;
	                          }
	                      current = flags.createElement(root);
	                      setInitialProperties(current, root, lanes);
	                      flags.head.appendChild(current);
	                      break;
	                    default:
	                      throw Error(formatProdErrorMessage(468, root));
	                  }
	                  current[internalInstanceKey] = finishedWork;
	                  markNodeAsHoistable(current);
	                  root = current;
	                }
	                finishedWork.stateNode = root;
	              }
	            else
	              offscreenSubtreeIsHidden ||
	                mountHoistable(ii, finishedWork.type, finishedWork.stateNode);
	          else
	            finishedWork.stateNode = acquireResource(
	              ii,
	              lanes,
	              finishedWork.memoizedProps
	            );
	        else
	          flags !== lanes
	            ? (null === flags
	                ? ((root = current.stateNode),
	                  null === root ||
	                    offscreenSubtreeWasHidden ||
	                    root.parentNode.removeChild(root))
	                : flags.count--,
	              null === lanes
	                ? offscreenSubtreeIsHidden ||
	                  mountHoistable(ii, finishedWork.type, finishedWork.stateNode)
	                : acquireResource(ii, lanes, finishedWork.memoizedProps))
	            : null === lanes &&
	              null !== finishedWork.stateNode &&
	              commitHostUpdate(
	                finishedWork,
	                finishedWork.memoizedProps,
	                current.memoizedProps
	              );
	      break;
	    case 27:
	      recursivelyTraverseMutationEffects(root, finishedWork, lanes);
	      commitReconciliationEffects(finishedWork);
	      flags & 512 &&
	        (offscreenSubtreeWasHidden ||
	          null === current ||
	          safelyDetachRef(current, current.return));
	      null !== current &&
	        flags & 4 &&
	        commitHostUpdate(
	          finishedWork,
	          finishedWork.memoizedProps,
	          current.memoizedProps
	        );
	      break;
	    case 5:
	      ii = offscreenDirectParentIsHidden;
	      offscreenDirectParentIsHidden = false;
	      recursivelyTraverseMutationEffects(root, finishedWork, lanes);
	      offscreenDirectParentIsHidden = ii;
	      commitReconciliationEffects(finishedWork);
	      flags & 512 &&
	        (offscreenSubtreeWasHidden ||
	          null === current ||
	          safelyDetachRef(current, current.return));
	      if (finishedWork.flags & 32) {
	        root = finishedWork.stateNode;
	        try {
	          setTextContent(root, ""), (viewTransitionMutationContext = !0);
	        } catch (error) {
	          captureCommitPhaseError(finishedWork, finishedWork.return, error);
	        }
	      }
	      flags & 4 &&
	        null != finishedWork.stateNode &&
	        ((root = finishedWork.memoizedProps),
	        commitHostUpdate(
	          finishedWork,
	          root,
	          null !== current ? current.memoizedProps : root
	        ));
	      flags & 1024 && (needsFormReset = true);
	      break;
	    case 6:
	      recursivelyTraverseMutationEffects(root, finishedWork, lanes);
	      commitReconciliationEffects(finishedWork);
	      if (flags & 4) {
	        if (null === finishedWork.stateNode)
	          throw Error(formatProdErrorMessage(162));
	        root = finishedWork.memoizedProps;
	        lanes = finishedWork.stateNode;
	        try {
	          (lanes.nodeValue = root), (viewTransitionMutationContext = !0);
	        } catch (error) {
	          captureCommitPhaseError(finishedWork, finishedWork.return, error);
	        }
	      }
	      break;
	    case 3:
	      viewTransitionMutationContext = false;
	      tagCaches = null;
	      ii = currentHoistableRoot;
	      currentHoistableRoot = getHoistableRoot(root.containerInfo);
	      recursivelyTraverseMutationEffects(root, finishedWork, lanes);
	      currentHoistableRoot = ii;
	      commitReconciliationEffects(finishedWork);
	      if (flags & 4 && null !== current && current.memoizedState.isDehydrated)
	        try {
	          retryIfBlockedOn(root.containerInfo);
	        } catch (error) {
	          captureCommitPhaseError(finishedWork, finishedWork.return, error);
	        }
	      needsFormReset &&
	        ((needsFormReset = false), recursivelyResetForms(finishedWork));
	      viewTransitionMutationContext = false;
	      break;
	    case 4:
	      flags = offscreenDirectParentIsHidden;
	      offscreenDirectParentIsHidden = offscreenSubtreeIsHidden;
	      current = pushMutationContext();
	      ii = currentHoistableRoot;
	      currentHoistableRoot = getHoistableRoot(
	        finishedWork.stateNode.containerInfo
	      );
	      recursivelyTraverseMutationEffects(root, finishedWork, lanes);
	      commitReconciliationEffects(finishedWork);
	      currentHoistableRoot = ii;
	      viewTransitionMutationContext &&
	        inUpdateViewTransition &&
	        (rootViewTransitionAffected = true);
	      viewTransitionMutationContext = current;
	      offscreenDirectParentIsHidden = flags;
	      break;
	    case 12:
	      recursivelyTraverseMutationEffects(root, finishedWork, lanes);
	      commitReconciliationEffects(finishedWork);
	      break;
	    case 31:
	      recursivelyTraverseMutationEffects(root, finishedWork, lanes);
	      commitReconciliationEffects(finishedWork);
	      flags & 4 &&
	        ((root = finishedWork.updateQueue),
	        null !== root &&
	          ((finishedWork.updateQueue = null),
	          attachSuspenseRetryListeners(finishedWork, root)));
	      break;
	    case 13:
	      recursivelyTraverseMutationEffects(root, finishedWork, lanes);
	      commitReconciliationEffects(finishedWork);
	      finishedWork.child.flags & 8192 &&
	        (null !== finishedWork.memoizedState) !==
	          (null !== current && null !== current.memoizedState) &&
	        (globalMostRecentFallbackTime = now());
	      flags & 4 &&
	        ((root = finishedWork.updateQueue),
	        null !== root &&
	          ((finishedWork.updateQueue = null),
	          attachSuspenseRetryListeners(finishedWork, root)));
	      break;
	    case 22:
	      ii = null !== finishedWork.memoizedState;
	      _eventPayloads$ii2 = null !== current && null !== current.memoizedState;
	      var prevOffscreenSubtreeIsHidden = offscreenSubtreeIsHidden,
	        prevOffscreenSubtreeWasHidden = offscreenSubtreeWasHidden,
	        prevOffscreenDirectParentIsHidden$166 = offscreenDirectParentIsHidden;
	      offscreenSubtreeIsHidden = prevOffscreenSubtreeIsHidden || ii;
	      offscreenDirectParentIsHidden =
	        prevOffscreenDirectParentIsHidden$166 || ii;
	      offscreenSubtreeWasHidden =
	        prevOffscreenSubtreeWasHidden || _eventPayloads$ii2;
	      recursivelyTraverseMutationEffects(root, finishedWork, lanes);
	      offscreenSubtreeWasHidden = prevOffscreenSubtreeWasHidden;
	      offscreenDirectParentIsHidden = prevOffscreenDirectParentIsHidden$166;
	      offscreenSubtreeIsHidden = prevOffscreenSubtreeIsHidden;
	      commitReconciliationEffects(finishedWork);
	      flags & 8192 &&
	        ((root = finishedWork.stateNode),
	        (root._visibility = ii ? root._visibility & -2 : root._visibility | 1),
	        !ii ||
	          null === current ||
	          _eventPayloads$ii2 ||
	          offscreenSubtreeIsHidden ||
	          offscreenSubtreeWasHidden ||
	          ((root = _eventPayloads$ii2 || offscreenSubtreeWasHidden),
	          (lanes = offscreenSubtreeIsHidden),
	          (current = offscreenSubtreeWasHidden),
	          (offscreenSubtreeIsHidden = ii || offscreenSubtreeIsHidden),
	          (offscreenSubtreeWasHidden = root),
	          recursivelyTraverseDisappearLayoutEffects(finishedWork, 2),
	          (offscreenSubtreeIsHidden = lanes),
	          (offscreenSubtreeWasHidden = current)),
	        (!ii && offscreenDirectParentIsHidden) ||
	          hideOrUnhideAllChildren(finishedWork, ii));
	      flags & 4 &&
	        ((root = finishedWork.updateQueue),
	        null !== root &&
	          ((lanes = root.retryQueue),
	          null !== lanes &&
	            ((root.retryQueue = null),
	            attachSuspenseRetryListeners(finishedWork, lanes))));
	      break;
	    case 19:
	      recursivelyTraverseMutationEffects(root, finishedWork, lanes);
	      commitReconciliationEffects(finishedWork);
	      flags & 4 &&
	        ((root = finishedWork.updateQueue),
	        null !== root &&
	          ((finishedWork.updateQueue = null),
	          attachSuspenseRetryListeners(finishedWork, root)));
	      break;
	    case 30:
	      flags & 512 &&
	        (offscreenSubtreeWasHidden ||
	          null === current ||
	          safelyDetachRef(current, current.return));
	      flags = pushMutationContext();
	      ii = inUpdateViewTransition;
	      _eventPayloads$ii2 = (lanes & 335544064) === lanes;
	      prevOffscreenSubtreeIsHidden = finishedWork.memoizedProps;
	      inUpdateViewTransition =
	        _eventPayloads$ii2 &&
	        "none" !==
	          getViewTransitionClassName(
	            prevOffscreenSubtreeIsHidden.default,
	            prevOffscreenSubtreeIsHidden.update
	          );
	      recursivelyTraverseMutationEffects(root, finishedWork, lanes);
	      commitReconciliationEffects(finishedWork);
	      _eventPayloads$ii2 &&
	        null !== current &&
	        viewTransitionMutationContext &&
	        (finishedWork.flags |= 4);
	      inUpdateViewTransition = ii;
	      viewTransitionMutationContext = flags;
	      break;
	    case 21:
	      break;
	    case 7:
	      flags & 512 &&
	        (offscreenSubtreeWasHidden ||
	          null === current ||
	          safelyDetachRef(current, current.return)),
	        current &&
	          null !== current.stateNode &&
	          (current.stateNode._fragmentFiber = finishedWork);
	    default:
	      recursivelyTraverseMutationEffects(root, finishedWork, lanes),
	        commitReconciliationEffects(finishedWork);
	  }
	}
	function commitReconciliationEffects(finishedWork) {
	  var flags = finishedWork.flags;
	  if (flags & 2) {
	    try {
	      for (
	        var hostParentFiber, parentFiber = finishedWork.return;
	        null !== parentFiber;

	      ) {
	        if (isHostParent(parentFiber)) {
	          hostParentFiber = parentFiber;
	          break;
	        }
	        parentFiber = parentFiber.return;
	      }
	      parentFiber = null;
	      for (var parent = finishedWork.return; null !== parent; ) {
	        if (isFragmentInstanceParent(parent)) {
	          var fragmentInstance = parent.stateNode;
	          null === parentFiber
	            ? (parentFiber = [fragmentInstance])
	            : parentFiber.push(fragmentInstance);
	        }
	        if (isFragmentInstanceHostBoundary(parent)) break;
	        parent = parent.return;
	      }
	      var JSCompiler_inline_result = parentFiber;
	      if (null == hostParentFiber) throw Error(formatProdErrorMessage(160));
	      switch (hostParentFiber.tag) {
	        case 27:
	          var parent$jscomp$0 = hostParentFiber.stateNode,
	            before = getHostSibling(finishedWork);
	          insertOrAppendPlacementNode(
	            finishedWork,
	            before,
	            parent$jscomp$0,
	            JSCompiler_inline_result
	          );
	          break;
	        case 5:
	          var parent$149 = hostParentFiber.stateNode;
	          hostParentFiber.flags & 32 &&
	            (setTextContent(parent$149, ""), (hostParentFiber.flags &= -33));
	          var before$150 = getHostSibling(finishedWork);
	          insertOrAppendPlacementNode(
	            finishedWork,
	            before$150,
	            parent$149,
	            JSCompiler_inline_result
	          );
	          break;
	        case 3:
	        case 4:
	          var parent$151 = hostParentFiber.stateNode.containerInfo,
	            before$152 = getHostSibling(finishedWork);
	          insertOrAppendPlacementNodeIntoContainer(
	            finishedWork,
	            before$152,
	            parent$151,
	            JSCompiler_inline_result
	          );
	          break;
	        default:
	          throw Error(formatProdErrorMessage(161));
	      }
	    } catch (error) {
	      captureCommitPhaseError(finishedWork, finishedWork.return, error);
	    }
	    finishedWork.flags &= -3;
	  }
	  flags & 4096 && (finishedWork.flags &= -4097);
	}
	function recursivelyResetForms(parentFiber) {
	  if (parentFiber.subtreeFlags & 1024)
	    for (parentFiber = parentFiber.child; null !== parentFiber; ) {
	      var fiber = parentFiber;
	      recursivelyResetForms(fiber);
	      5 === fiber.tag &&
	        fiber.flags & 1024 &&
	        ((fiber = fiber.stateNode),
	        (_enabled = true),
	        fiber.reset(),
	        (_enabled = false));
	      parentFiber = parentFiber.sibling;
	    }
	}
	function recursivelyTraverseAfterMutationEffects(root, parentFiber) {
	  if (parentFiber.subtreeFlags & 9270)
	    for (parentFiber = parentFiber.child; null !== parentFiber; )
	      commitAfterMutationEffectsOnFiber(parentFiber, root),
	        (parentFiber = parentFiber.sibling);
	  else measureNestedViewTransitions(parentFiber);
	}
	function commitAfterMutationEffectsOnFiber(finishedWork, root) {
	  var current = finishedWork.alternate;
	  if (null === current) commitEnterViewTransitions(finishedWork, false);
	  else
	    switch (finishedWork.tag) {
	      case 3:
	        rootViewTransitionNameCanceled = viewTransitionContextChanged = false;
	        pushViewTransitionCancelableScope();
	        recursivelyTraverseAfterMutationEffects(root, finishedWork);
	        if (!viewTransitionContextChanged && !rootViewTransitionAffected) {
	          finishedWork = viewTransitionCancelableChildren;
	          if (null !== finishedWork)
	            for (var i = 0; i < finishedWork.length; i += 3) {
	              current = finishedWork[i];
	              var oldName = finishedWork[i + 1];
	              restoreViewTransitionName(current, finishedWork[i + 2]);
	              current = current.ownerDocument.documentElement;
	              null !== current &&
	                current.animate(
	                  { opacity: [0, 0], pointerEvents: ["none", "none"] },
	                  {
	                    duration: 0,
	                    fill: "forwards",
	                    pseudoElement: "::view-transition-group(" + oldName + ")"
	                  }
	                );
	            }
	          finishedWork = root.containerInfo;
	          finishedWork =
	            9 === finishedWork.nodeType
	              ? finishedWork.documentElement
	              : finishedWork.ownerDocument.documentElement;
	          null !== finishedWork &&
	            "" === finishedWork.style.viewTransitionName &&
	            ((finishedWork.style.viewTransitionName = "none"),
	            finishedWork.animate(
	              { opacity: [0, 0], pointerEvents: ["none", "none"] },
	              {
	                duration: 0,
	                fill: "forwards",
	                pseudoElement: "::view-transition-group(root)"
	              }
	            ),
	            finishedWork.animate(
	              { width: [0, 0], height: [0, 0] },
	              {
	                duration: 0,
	                fill: "forwards",
	                pseudoElement: "::view-transition"
	              }
	            ));
	          rootViewTransitionNameCanceled = true;
	        }
	        viewTransitionCancelableChildren = null;
	        break;
	      case 5:
	        recursivelyTraverseAfterMutationEffects(root, finishedWork);
	        break;
	      case 4:
	        i = viewTransitionContextChanged;
	        viewTransitionContextChanged = false;
	        recursivelyTraverseAfterMutationEffects(root, finishedWork);
	        viewTransitionContextChanged && (rootViewTransitionAffected = true);
	        viewTransitionContextChanged = i;
	        break;
	      case 22:
	        null === finishedWork.memoizedState &&
	          (null !== current.memoizedState
	            ? commitEnterViewTransitions(finishedWork, false)
	            : recursivelyTraverseAfterMutationEffects(root, finishedWork));
	        break;
	      case 30:
	        i = viewTransitionContextChanged;
	        oldName = pushViewTransitionCancelableScope();
	        viewTransitionContextChanged = false;
	        recursivelyTraverseAfterMutationEffects(root, finishedWork);
	        viewTransitionContextChanged && (finishedWork.flags |= 4);
	        var props = finishedWork.memoizedProps,
	          state = finishedWork.stateNode;
	        root = getViewTransitionName(props, state);
	        state = getViewTransitionName(current.memoizedProps, state);
	        var className = getViewTransitionClassName(props.default, props.update);
	        "none" === className
	          ? (root = false)
	          : ((props = current.memoizedState),
	            (current.memoizedState = null),
	            (current = finishedWork.child),
	            (viewTransitionHostInstanceIdx = 0),
	            (root = measureViewTransitionHostInstancesRecursive(
	              finishedWork,
	              current,
	              root,
	              state,
	              className,
	              props,
	              true
	            )),
	            viewTransitionHostInstanceIdx !==
	              (null === props ? 0 : props.length) &&
	              (finishedWork.flags |= 32));
	        0 !== (finishedWork.flags & 4) && root
	          ? (scheduleViewTransitionEvent(
	              finishedWork,
	              finishedWork.memoizedProps.onUpdate
	            ),
	            (viewTransitionCancelableChildren = oldName))
	          : null !== oldName &&
	            (oldName.push.apply(oldName, viewTransitionCancelableChildren),
	            (viewTransitionCancelableChildren = oldName));
	        viewTransitionContextChanged = 0 !== (finishedWork.flags & 32) ? true : i;
	        break;
	      default:
	        recursivelyTraverseAfterMutationEffects(root, finishedWork);
	    }
	}
	function recursivelyTraverseLayoutEffects(root, parentFiber) {
	  if (parentFiber.subtreeFlags & 8772)
	    for (parentFiber = parentFiber.child; null !== parentFiber; )
	      commitLayoutEffectOnFiber(root, parentFiber.alternate, parentFiber),
	        (parentFiber = parentFiber.sibling);
	}
	function recursivelyTraverseDisappearLayoutEffects(
	  parentFiber,
	  layoutEffectTraversalFlags$jscomp$0
	) {
	  for (parentFiber = parentFiber.child; null !== parentFiber; ) {
	    var finishedWork = parentFiber,
	      layoutEffectTraversalFlags = layoutEffectTraversalFlags$jscomp$0;
	    switch (finishedWork.tag) {
	      case 0:
	      case 11:
	      case 14:
	      case 15:
	        commitHookEffectListUnmount(4, finishedWork, finishedWork.return);
	        recursivelyTraverseDisappearLayoutEffects(
	          finishedWork,
	          layoutEffectTraversalFlags
	        );
	        break;
	      case 1:
	        safelyDetachRef(finishedWork, finishedWork.return);
	        var instance = finishedWork.stateNode;
	        "function" === typeof instance.componentWillUnmount &&
	          safelyCallComponentWillUnmount(
	            finishedWork,
	            finishedWork.return,
	            instance
	          );
	        recursivelyTraverseDisappearLayoutEffects(
	          finishedWork,
	          layoutEffectTraversalFlags
	        );
	        break;
	      case 27:
	        0 !== (layoutEffectTraversalFlags & 2) &&
	          releaseSingletonInstance(
	            finishedWork.stateNode,
	            finishedWork.type,
	            finishedWork.memoizedProps
	          );
	      case 5:
	        safelyDetachRef(finishedWork, finishedWork.return);
	        (5 !== finishedWork.tag && 27 !== finishedWork.tag) ||
	          commitFragmentInstanceDeletionEffects(finishedWork);
	        recursivelyTraverseDisappearLayoutEffects(
	          finishedWork,
	          layoutEffectTraversalFlags
	        );
	        break;
	      case 6:
	        commitFragmentInstanceDeletionEffects(finishedWork);
	        break;
	      case 26:
	        safelyDetachRef(finishedWork, finishedWork.return);
	        instance = finishedWork.stateNode;
	        null !== finishedWork.memoizedState ||
	          null === instance ||
	          offscreenSubtreeWasHidden ||
	          instance.parentNode.removeChild(instance);
	        recursivelyTraverseDisappearLayoutEffects(
	          finishedWork,
	          layoutEffectTraversalFlags
	        );
	        break;
	      case 22:
	        null === finishedWork.memoizedState &&
	          recursivelyTraverseDisappearLayoutEffects(
	            finishedWork,
	            layoutEffectTraversalFlags
	          );
	        break;
	      case 30:
	        safelyDetachRef(finishedWork, finishedWork.return);
	        recursivelyTraverseDisappearLayoutEffects(
	          finishedWork,
	          layoutEffectTraversalFlags
	        );
	        break;
	      case 7:
	        safelyDetachRef(finishedWork, finishedWork.return);
	      default:
	        recursivelyTraverseDisappearLayoutEffects(
	          finishedWork,
	          layoutEffectTraversalFlags
	        );
	    }
	    parentFiber = parentFiber.sibling;
	  }
	}
	function recursivelyTraverseReappearLayoutEffects(
	  finishedRoot$jscomp$0,
	  parentFiber,
	  layoutEffectTraversalFlags
	) {
	  layoutEffectTraversalFlags =
	    0 !== (parentFiber.subtreeFlags & 8772)
	      ? layoutEffectTraversalFlags
	      : layoutEffectTraversalFlags & -2;
	  for (parentFiber = parentFiber.child; null !== parentFiber; ) {
	    var current = parentFiber.alternate,
	      finishedRoot = finishedRoot$jscomp$0,
	      finishedWork = parentFiber,
	      flags = finishedWork.flags,
	      includeWorkInProgressEffects = 0 !== (layoutEffectTraversalFlags & 1);
	    switch (finishedWork.tag) {
	      case 0:
	      case 11:
	      case 15:
	        recursivelyTraverseReappearLayoutEffects(
	          finishedRoot,
	          finishedWork,
	          layoutEffectTraversalFlags
	        );
	        commitHookEffectListMount(4, finishedWork);
	        break;
	      case 1:
	        recursivelyTraverseReappearLayoutEffects(
	          finishedRoot,
	          finishedWork,
	          layoutEffectTraversalFlags
	        );
	        current = finishedWork;
	        finishedRoot = current.stateNode;
	        if ("function" === typeof finishedRoot.componentDidMount)
	          try {
	            finishedRoot.componentDidMount();
	          } catch (error) {
	            captureCommitPhaseError(current, current.return, error);
	          }
	        current = finishedWork;
	        finishedRoot = current.updateQueue;
	        if (null !== finishedRoot) {
	          var instance = current.stateNode;
	          try {
	            var hiddenCallbacks = finishedRoot.shared.hiddenCallbacks;
	            if (null !== hiddenCallbacks)
	              for (
	                finishedRoot.shared.hiddenCallbacks = null, finishedRoot = 0;
	                finishedRoot < hiddenCallbacks.length;
	                finishedRoot++
	              )
	                callCallback(hiddenCallbacks[finishedRoot], instance);
	          } catch (error) {
	            captureCommitPhaseError(current, current.return, error);
	          }
	        }
	        includeWorkInProgressEffects &&
	          flags & 64 &&
	          commitClassCallbacks(finishedWork);
	        safelyAttachRef(finishedWork, finishedWork.return);
	        break;
	      case 27:
	        0 !== (layoutEffectTraversalFlags & 2) &&
	          commitHostSingletonAcquisition(finishedWork);
	      case 5:
	        (5 !== finishedWork.tag && 27 !== finishedWork.tag) ||
	          commitFragmentInstanceInsertionEffects(finishedWork);
	        recursivelyTraverseReappearLayoutEffects(
	          finishedRoot,
	          finishedWork,
	          layoutEffectTraversalFlags
	        );
	        includeWorkInProgressEffects &&
	          null === current &&
	          flags & 4 &&
	          commitHostMount(finishedWork);
	        safelyAttachRef(finishedWork, finishedWork.return);
	        break;
	      case 6:
	        commitFragmentInstanceInsertionEffects(finishedWork);
	        break;
	      case 26:
	        instance = finishedWork.stateNode;
	        null !== finishedWork.memoizedState ||
	          null === instance ||
	          offscreenSubtreeIsHidden ||
	          mountHoistable(
	            getHoistableRoot(instance.ownerDocument),
	            finishedWork.type,
	            instance
	          );
	        recursivelyTraverseReappearLayoutEffects(
	          finishedRoot,
	          finishedWork,
	          layoutEffectTraversalFlags
	        );
	        includeWorkInProgressEffects &&
	          null === current &&
	          flags & 4 &&
	          commitHostMount(finishedWork);
	        safelyAttachRef(finishedWork, finishedWork.return);
	        break;
	      case 12:
	        recursivelyTraverseReappearLayoutEffects(
	          finishedRoot,
	          finishedWork,
	          layoutEffectTraversalFlags
	        );
	        break;
	      case 31:
	        recursivelyTraverseReappearLayoutEffects(
	          finishedRoot,
	          finishedWork,
	          layoutEffectTraversalFlags
	        );
	        includeWorkInProgressEffects &&
	          flags & 4 &&
	          commitActivityHydrationCallbacks(finishedRoot, finishedWork);
	        break;
	      case 13:
	        recursivelyTraverseReappearLayoutEffects(
	          finishedRoot,
	          finishedWork,
	          layoutEffectTraversalFlags
	        );
	        includeWorkInProgressEffects &&
	          flags & 4 &&
	          commitSuspenseHydrationCallbacks(finishedRoot, finishedWork);
	        break;
	      case 22:
	        null === finishedWork.memoizedState &&
	          recursivelyTraverseReappearLayoutEffects(
	            finishedRoot,
	            finishedWork,
	            layoutEffectTraversalFlags
	          );
	        safelyAttachRef(finishedWork, finishedWork.return);
	        break;
	      case 30:
	        recursivelyTraverseReappearLayoutEffects(
	          finishedRoot,
	          finishedWork,
	          layoutEffectTraversalFlags
	        );
	        safelyAttachRef(finishedWork, finishedWork.return);
	        break;
	      case 7:
	        safelyAttachRef(finishedWork, finishedWork.return);
	      default:
	        recursivelyTraverseReappearLayoutEffects(
	          finishedRoot,
	          finishedWork,
	          layoutEffectTraversalFlags
	        );
	    }
	    parentFiber = parentFiber.sibling;
	  }
	}
	function commitOffscreenPassiveMountEffects(current, finishedWork) {
	  var previousCache = null;
	  null !== current &&
	    null !== current.memoizedState &&
	    null !== current.memoizedState.cachePool &&
	    (previousCache = current.memoizedState.cachePool.pool);
	  current = null;
	  null !== finishedWork.memoizedState &&
	    null !== finishedWork.memoizedState.cachePool &&
	    (current = finishedWork.memoizedState.cachePool.pool);
	  current !== previousCache &&
	    (null != current && current.refCount++,
	    null != previousCache && releaseCache(previousCache));
	}
	function commitCachePassiveMountEffect(current, finishedWork) {
	  current = null;
	  null !== finishedWork.alternate &&
	    (current = finishedWork.alternate.memoizedState.cache);
	  finishedWork = finishedWork.memoizedState.cache;
	  finishedWork !== current &&
	    (finishedWork.refCount++, null != current && releaseCache(current));
	}
	function recursivelyTraversePassiveMountEffects(
	  root,
	  parentFiber,
	  committedLanes,
	  committedTransitions
	) {
	  var isViewTransitionEligible =
	    (committedLanes & 335544064) === committedLanes;
	  if (parentFiber.subtreeFlags & (isViewTransitionEligible ? 10262 : 10256))
	    for (parentFiber = parentFiber.child; null !== parentFiber; )
	      commitPassiveMountOnFiber(
	        root,
	        parentFiber,
	        committedLanes,
	        committedTransitions
	      ),
	        (parentFiber = parentFiber.sibling);
	  else isViewTransitionEligible && restoreNestedViewTransitions(parentFiber);
	}
	function commitPassiveMountOnFiber(
	  finishedRoot,
	  finishedWork,
	  committedLanes,
	  committedTransitions
	) {
	  var isViewTransitionEligible =
	    (committedLanes & 335544064) === committedLanes;
	  isViewTransitionEligible &&
	    null === finishedWork.alternate &&
	    null !== finishedWork.return &&
	    null !== finishedWork.return.alternate &&
	    restoreEnterOrExitViewTransitions(finishedWork);
	  var flags = finishedWork.flags;
	  switch (finishedWork.tag) {
	    case 0:
	    case 11:
	    case 15:
	      recursivelyTraversePassiveMountEffects(
	        finishedRoot,
	        finishedWork,
	        committedLanes,
	        committedTransitions
	      );
	      flags & 2048 && commitHookEffectListMount(9, finishedWork);
	      break;
	    case 1:
	      recursivelyTraversePassiveMountEffects(
	        finishedRoot,
	        finishedWork,
	        committedLanes,
	        committedTransitions
	      );
	      break;
	    case 3:
	      recursivelyTraversePassiveMountEffects(
	        finishedRoot,
	        finishedWork,
	        committedLanes,
	        committedTransitions
	      );
	      isViewTransitionEligible &&
	        rootViewTransitionNameCanceled &&
	        ((finishedRoot = finishedRoot.containerInfo),
	        (finishedRoot =
	          9 === finishedRoot.nodeType
	            ? finishedRoot.body
	            : "HTML" === finishedRoot.nodeName
	              ? finishedRoot.ownerDocument.body
	              : finishedRoot),
	        "root" === finishedRoot.style.viewTransitionName &&
	          (finishedRoot.style.viewTransitionName = ""),
	        (finishedRoot = finishedRoot.ownerDocument.documentElement),
	        null !== finishedRoot &&
	          "none" === finishedRoot.style.viewTransitionName &&
	          (finishedRoot.style.viewTransitionName = ""));
	      flags & 2048 &&
	        ((flags = null),
	        null !== finishedWork.alternate &&
	          (flags = finishedWork.alternate.memoizedState.cache),
	        (finishedWork = finishedWork.memoizedState.cache),
	        finishedWork !== flags &&
	          (finishedWork.refCount++, null != flags && releaseCache(flags)));
	      break;
	    case 12:
	      if (flags & 2048) {
	        recursivelyTraversePassiveMountEffects(
	          finishedRoot,
	          finishedWork,
	          committedLanes,
	          committedTransitions
	        );
	        flags = finishedWork.stateNode;
	        try {
	          var _finishedWork$memoize2 = finishedWork.memoizedProps,
	            id = _finishedWork$memoize2.id,
	            onPostCommit = _finishedWork$memoize2.onPostCommit;
	          "function" === typeof onPostCommit &&
	            onPostCommit(
	              id,
	              null === finishedWork.alternate ? "mount" : "update",
	              flags.passiveEffectDuration,
	              -0
	            );
	        } catch (error) {
	          captureCommitPhaseError(finishedWork, finishedWork.return, error);
	        }
	      } else
	        recursivelyTraversePassiveMountEffects(
	          finishedRoot,
	          finishedWork,
	          committedLanes,
	          committedTransitions
	        );
	      break;
	    case 31:
	      recursivelyTraversePassiveMountEffects(
	        finishedRoot,
	        finishedWork,
	        committedLanes,
	        committedTransitions
	      );
	      break;
	    case 13:
	      recursivelyTraversePassiveMountEffects(
	        finishedRoot,
	        finishedWork,
	        committedLanes,
	        committedTransitions
	      );
	      break;
	    case 23:
	      break;
	    case 22:
	      _finishedWork$memoize2 = finishedWork.stateNode;
	      id = finishedWork.alternate;
	      null !== finishedWork.memoizedState
	        ? (isViewTransitionEligible &&
	            null !== id &&
	            null === id.memoizedState &&
	            restoreEnterOrExitViewTransitions(id),
	          _finishedWork$memoize2._visibility & 2
	            ? recursivelyTraversePassiveMountEffects(
	                finishedRoot,
	                finishedWork,
	                committedLanes,
	                committedTransitions
	              )
	            : recursivelyTraverseAtomicPassiveEffects(
	                finishedRoot,
	                finishedWork
	              ))
	        : (isViewTransitionEligible &&
	            null !== id &&
	            null !== id.memoizedState &&
	            restoreEnterOrExitViewTransitions(finishedWork),
	          _finishedWork$memoize2._visibility & 2
	            ? recursivelyTraversePassiveMountEffects(
	                finishedRoot,
	                finishedWork,
	                committedLanes,
	                committedTransitions
	              )
	            : ((_finishedWork$memoize2._visibility |= 2),
	              recursivelyTraverseReconnectPassiveEffects(
	                finishedRoot,
	                finishedWork,
	                committedLanes,
	                committedTransitions,
	                0 !== (finishedWork.subtreeFlags & 10256) || false
	              )));
	      flags & 2048 && commitOffscreenPassiveMountEffects(id, finishedWork);
	      break;
	    case 24:
	      recursivelyTraversePassiveMountEffects(
	        finishedRoot,
	        finishedWork,
	        committedLanes,
	        committedTransitions
	      );
	      flags & 2048 &&
	        commitCachePassiveMountEffect(finishedWork.alternate, finishedWork);
	      break;
	    case 30:
	      isViewTransitionEligible &&
	        ((flags = finishedWork.alternate),
	        null !== flags &&
	          (restoreViewTransitionOnHostInstances(flags.child, true),
	          restoreViewTransitionOnHostInstances(finishedWork.child, true)));
	      recursivelyTraversePassiveMountEffects(
	        finishedRoot,
	        finishedWork,
	        committedLanes,
	        committedTransitions
	      );
	      break;
	    default:
	      recursivelyTraversePassiveMountEffects(
	        finishedRoot,
	        finishedWork,
	        committedLanes,
	        committedTransitions
	      );
	  }
	}
	function recursivelyTraverseReconnectPassiveEffects(
	  finishedRoot$jscomp$0,
	  parentFiber,
	  committedLanes$jscomp$0,
	  committedTransitions$jscomp$0,
	  includeWorkInProgressEffects
	) {
	  includeWorkInProgressEffects =
	    includeWorkInProgressEffects &&
	    (0 !== (parentFiber.subtreeFlags & 10256) || false);
	  for (parentFiber = parentFiber.child; null !== parentFiber; ) {
	    var finishedRoot = finishedRoot$jscomp$0,
	      finishedWork = parentFiber,
	      committedLanes = committedLanes$jscomp$0,
	      committedTransitions = committedTransitions$jscomp$0,
	      flags = finishedWork.flags;
	    switch (finishedWork.tag) {
	      case 0:
	      case 11:
	      case 15:
	        recursivelyTraverseReconnectPassiveEffects(
	          finishedRoot,
	          finishedWork,
	          committedLanes,
	          committedTransitions,
	          includeWorkInProgressEffects
	        );
	        commitHookEffectListMount(8, finishedWork);
	        break;
	      case 23:
	        break;
	      case 22:
	        var instance = finishedWork.stateNode;
	        null !== finishedWork.memoizedState
	          ? instance._visibility & 2
	            ? recursivelyTraverseReconnectPassiveEffects(
	                finishedRoot,
	                finishedWork,
	                committedLanes,
	                committedTransitions,
	                includeWorkInProgressEffects
	              )
	            : recursivelyTraverseAtomicPassiveEffects(
	                finishedRoot,
	                finishedWork
	              )
	          : ((instance._visibility |= 2),
	            recursivelyTraverseReconnectPassiveEffects(
	              finishedRoot,
	              finishedWork,
	              committedLanes,
	              committedTransitions,
	              includeWorkInProgressEffects
	            ));
	        includeWorkInProgressEffects &&
	          flags & 2048 &&
	          commitOffscreenPassiveMountEffects(
	            finishedWork.alternate,
	            finishedWork
	          );
	        break;
	      case 24:
	        recursivelyTraverseReconnectPassiveEffects(
	          finishedRoot,
	          finishedWork,
	          committedLanes,
	          committedTransitions,
	          includeWorkInProgressEffects
	        );
	        includeWorkInProgressEffects &&
	          flags & 2048 &&
	          commitCachePassiveMountEffect(finishedWork.alternate, finishedWork);
	        break;
	      default:
	        recursivelyTraverseReconnectPassiveEffects(
	          finishedRoot,
	          finishedWork,
	          committedLanes,
	          committedTransitions,
	          includeWorkInProgressEffects
	        );
	    }
	    parentFiber = parentFiber.sibling;
	  }
	}
	function recursivelyTraverseAtomicPassiveEffects(
	  finishedRoot$jscomp$0,
	  parentFiber
	) {
	  if (parentFiber.subtreeFlags & 10256)
	    for (parentFiber = parentFiber.child; null !== parentFiber; ) {
	      var finishedRoot = finishedRoot$jscomp$0,
	        finishedWork = parentFiber,
	        flags = finishedWork.flags;
	      switch (finishedWork.tag) {
	        case 22:
	          recursivelyTraverseAtomicPassiveEffects(finishedRoot, finishedWork);
	          flags & 2048 &&
	            commitOffscreenPassiveMountEffects(
	              finishedWork.alternate,
	              finishedWork
	            );
	          break;
	        case 24:
	          recursivelyTraverseAtomicPassiveEffects(finishedRoot, finishedWork);
	          flags & 2048 &&
	            commitCachePassiveMountEffect(finishedWork.alternate, finishedWork);
	          break;
	        default:
	          recursivelyTraverseAtomicPassiveEffects(finishedRoot, finishedWork);
	      }
	      parentFiber = parentFiber.sibling;
	    }
	}
	var suspenseyCommitFlag = 8192;
	function recursivelyAccumulateSuspenseyCommit(
	  parentFiber,
	  committedLanes,
	  suspendedState
	) {
	  if (parentFiber.subtreeFlags & suspenseyCommitFlag)
	    for (parentFiber = parentFiber.child; null !== parentFiber; )
	      accumulateSuspenseyCommitOnFiber(
	        parentFiber,
	        committedLanes,
	        suspendedState
	      ),
	        (parentFiber = parentFiber.sibling);
	}
	function accumulateSuspenseyCommitOnFiber(
	  fiber,
	  committedLanes,
	  suspendedState
	) {
	  switch (fiber.tag) {
	    case 26:
	      recursivelyAccumulateSuspenseyCommit(
	        fiber,
	        committedLanes,
	        suspendedState
	      );
	      fiber.flags & suspenseyCommitFlag &&
	        (null !== fiber.memoizedState
	          ? suspendResource(
	              suspendedState,
	              currentHoistableRoot,
	              fiber.memoizedState,
	              fiber.memoizedProps
	            )
	          : ((fiber = fiber.stateNode),
	            (committedLanes & 335544128) === committedLanes &&
	              suspendInstance(suspendedState, fiber)));
	      break;
	    case 5:
	      recursivelyAccumulateSuspenseyCommit(
	        fiber,
	        committedLanes,
	        suspendedState
	      );
	      fiber.flags & suspenseyCommitFlag &&
	        ((fiber = fiber.stateNode),
	        (committedLanes & 335544128) === committedLanes &&
	          suspendInstance(suspendedState, fiber));
	      break;
	    case 3:
	    case 4:
	      var previousHoistableRoot = currentHoistableRoot;
	      currentHoistableRoot = getHoistableRoot(fiber.stateNode.containerInfo);
	      recursivelyAccumulateSuspenseyCommit(
	        fiber,
	        committedLanes,
	        suspendedState
	      );
	      currentHoistableRoot = previousHoistableRoot;
	      break;
	    case 22:
	      null === fiber.memoizedState &&
	        ((previousHoistableRoot = fiber.alternate),
	        null !== previousHoistableRoot &&
	        null !== previousHoistableRoot.memoizedState
	          ? ((previousHoistableRoot = suspenseyCommitFlag),
	            (suspenseyCommitFlag = 16777216),
	            recursivelyAccumulateSuspenseyCommit(
	              fiber,
	              committedLanes,
	              suspendedState
	            ),
	            (suspenseyCommitFlag = previousHoistableRoot))
	          : recursivelyAccumulateSuspenseyCommit(
	              fiber,
	              committedLanes,
	              suspendedState
	            ));
	      break;
	    case 30:
	      if (
	        0 !== (fiber.flags & suspenseyCommitFlag) &&
	        ((previousHoistableRoot = fiber.memoizedProps.name),
	        null != previousHoistableRoot && "auto" !== previousHoistableRoot)
	      ) {
	        var state = fiber.stateNode;
	        state.paired = null;
	        null === appearingViewTransitions &&
	          (appearingViewTransitions = new Map());
	        appearingViewTransitions.set(previousHoistableRoot, state);
	      }
	      recursivelyAccumulateSuspenseyCommit(
	        fiber,
	        committedLanes,
	        suspendedState
	      );
	      break;
	    default:
	      recursivelyAccumulateSuspenseyCommit(
	        fiber,
	        committedLanes,
	        suspendedState
	      );
	  }
	}
	function detachAlternateSiblings(parentFiber) {
	  var previousFiber = parentFiber.alternate;
	  if (
	    null !== previousFiber &&
	    ((parentFiber = previousFiber.child), null !== parentFiber)
	  ) {
	    previousFiber.child = null;
	    do
	      (previousFiber = parentFiber.sibling),
	        (parentFiber.sibling = null),
	        (parentFiber = previousFiber);
	    while (null !== parentFiber);
	  }
	}
	function recursivelyTraversePassiveUnmountEffects(parentFiber) {
	  var deletions = parentFiber.deletions;
	  if (0 !== (parentFiber.flags & 16)) {
	    if (null !== deletions)
	      for (var i = 0; i < deletions.length; i++) {
	        var childToDelete = deletions[i];
	        nextEffect = childToDelete;
	        commitPassiveUnmountEffectsInsideOfDeletedTree_begin(
	          childToDelete,
	          parentFiber
	        );
	      }
	    detachAlternateSiblings(parentFiber);
	  }
	  if (parentFiber.subtreeFlags & 10256)
	    for (parentFiber = parentFiber.child; null !== parentFiber; )
	      commitPassiveUnmountOnFiber(parentFiber),
	        (parentFiber = parentFiber.sibling);
	}
	function commitPassiveUnmountOnFiber(finishedWork) {
	  switch (finishedWork.tag) {
	    case 0:
	    case 11:
	    case 15:
	      recursivelyTraversePassiveUnmountEffects(finishedWork);
	      finishedWork.flags & 2048 &&
	        commitHookEffectListUnmount(9, finishedWork, finishedWork.return);
	      break;
	    case 3:
	      recursivelyTraversePassiveUnmountEffects(finishedWork);
	      break;
	    case 12:
	      recursivelyTraversePassiveUnmountEffects(finishedWork);
	      break;
	    case 22:
	      var instance = finishedWork.stateNode;
	      null !== finishedWork.memoizedState &&
	      instance._visibility & 2 &&
	      (null === finishedWork.return || 13 !== finishedWork.return.tag)
	        ? ((instance._visibility &= -3),
	          recursivelyTraverseDisconnectPassiveEffects(finishedWork))
	        : recursivelyTraversePassiveUnmountEffects(finishedWork);
	      break;
	    default:
	      recursivelyTraversePassiveUnmountEffects(finishedWork);
	  }
	}
	function recursivelyTraverseDisconnectPassiveEffects(parentFiber) {
	  var deletions = parentFiber.deletions;
	  if (0 !== (parentFiber.flags & 16)) {
	    if (null !== deletions)
	      for (var i = 0; i < deletions.length; i++) {
	        var childToDelete = deletions[i];
	        nextEffect = childToDelete;
	        commitPassiveUnmountEffectsInsideOfDeletedTree_begin(
	          childToDelete,
	          parentFiber
	        );
	      }
	    detachAlternateSiblings(parentFiber);
	  }
	  for (parentFiber = parentFiber.child; null !== parentFiber; ) {
	    deletions = parentFiber;
	    switch (deletions.tag) {
	      case 0:
	      case 11:
	      case 15:
	        commitHookEffectListUnmount(8, deletions, deletions.return);
	        recursivelyTraverseDisconnectPassiveEffects(deletions);
	        break;
	      case 22:
	        i = deletions.stateNode;
	        i._visibility & 2 &&
	          ((i._visibility &= -3),
	          recursivelyTraverseDisconnectPassiveEffects(deletions));
	        break;
	      default:
	        recursivelyTraverseDisconnectPassiveEffects(deletions);
	    }
	    parentFiber = parentFiber.sibling;
	  }
	}
	function commitPassiveUnmountEffectsInsideOfDeletedTree_begin(
	  deletedSubtreeRoot,
	  nearestMountedAncestor
	) {
	  for (; null !== nextEffect; ) {
	    var fiber = nextEffect;
	    switch (fiber.tag) {
	      case 0:
	      case 11:
	      case 15:
	        commitHookEffectListUnmount(8, fiber, nearestMountedAncestor);
	        break;
	      case 23:
	      case 22:
	        if (
	          null !== fiber.memoizedState &&
	          null !== fiber.memoizedState.cachePool
	        ) {
	          var cache = fiber.memoizedState.cachePool.pool;
	          null != cache && cache.refCount++;
	        }
	        break;
	      case 24:
	        releaseCache(fiber.memoizedState.cache);
	    }
	    cache = fiber.child;
	    if (null !== cache) (cache.return = fiber), (nextEffect = cache);
	    else
	      a: for (fiber = deletedSubtreeRoot; null !== nextEffect; ) {
	        cache = nextEffect;
	        var sibling = cache.sibling,
	          returnFiber = cache.return;
	        detachFiberAfterEffects(cache);
	        if (cache === fiber) {
	          nextEffect = null;
	          break a;
	        }
	        if (null !== sibling) {
	          sibling.return = returnFiber;
	          nextEffect = sibling;
	          break a;
	        }
	        nextEffect = returnFiber;
	      }
	  }
	}
	var DefaultAsyncDispatcher = {
	    getCacheForType: function (resourceType) {
	      var cache = readContext(CacheContext),
	        cacheForType = cache.data.get(resourceType);
	      void 0 === cacheForType &&
	        ((cacheForType = resourceType()),
	        cache.data.set(resourceType, cacheForType));
	      return cacheForType;
	    },
	    cacheSignal: function () {
	      return readContext(CacheContext).controller.signal;
	    }
	  },
	  PossiblyWeakMap = "function" === typeof WeakMap ? WeakMap : Map,
	  executionContext = 0,
	  workInProgressRoot = null,
	  workInProgress = null,
	  workInProgressRootRenderLanes = 0,
	  workInProgressSuspendedReason = 0,
	  workInProgressThrownValue = null,
	  workInProgressRootDidSkipSuspendedSiblings = false,
	  workInProgressRootIsPrerendering = false,
	  workInProgressRootDidAttachPingListener = false,
	  entangledRenderLanes = 0,
	  workInProgressRootExitStatus = 0,
	  workInProgressRootSkippedLanes = 0,
	  workInProgressRootInterleavedUpdatedLanes = 0,
	  workInProgressRootPingedLanes = 0,
	  workInProgressDeferredLane = 0,
	  workInProgressSuspendedRetryLanes = 0,
	  workInProgressRootConcurrentErrors = null,
	  workInProgressRootRecoverableErrors = null,
	  workInProgressRootDidIncludeRecursiveRenderUpdate = false,
	  globalMostRecentFallbackTime = 0,
	  globalMostRecentTransitionTime = 0,
	  workInProgressRootRenderTargetTime = Infinity,
	  workInProgressTransitions = null,
	  legacyErrorBoundariesThatAlreadyFailed = null,
	  pendingEffectsStatus = 0,
	  pendingEffectsRoot = null,
	  pendingFinishedWork = null,
	  pendingEffectsLanes = 0,
	  pendingEffectsRemainingLanes = 0,
	  pendingPassiveTransitions = null,
	  pendingRecoverableErrors = null,
	  pendingViewTransition = null,
	  pendingViewTransitionEvents = null,
	  pendingTransitionTypes = null,
	  nestedUpdateCount = 0,
	  rootWithNestedUpdates = null;
	function requestUpdateLane() {
	  return 0 !== (executionContext & 2) && 0 !== workInProgressRootRenderLanes
	    ? workInProgressRootRenderLanes & -workInProgressRootRenderLanes
	    : null !== ReactSharedInternals.T
	      ? requestTransitionLane()
	      : resolveUpdatePriority();
	}
	function requestDeferredLane() {
	  if (0 === workInProgressDeferredLane)
	    if (0 === (workInProgressRootRenderLanes & 536870912) || isHydrating) {
	      var lane = nextTransitionDeferredLane;
	      nextTransitionDeferredLane <<= 1;
	      0 === (nextTransitionDeferredLane & 3932160) &&
	        (nextTransitionDeferredLane = 262144);
	      workInProgressDeferredLane = lane;
	    } else workInProgressDeferredLane = 536870912;
	  lane = suspenseHandlerStackCursor.current;
	  null !== lane && (lane.flags |= 32);
	  return workInProgressDeferredLane;
	}
	function scheduleViewTransitionEvent(fiber, callback) {
	  if (null != callback) {
	    var state = fiber.stateNode,
	      instance = state.ref;
	    null === instance &&
	      (instance = state.ref =
	        createViewTransitionInstance(
	          getViewTransitionName(fiber.memoizedProps, state)
	        ));
	    null === pendingViewTransitionEvents && (pendingViewTransitionEvents = []);
	    pendingViewTransitionEvents.push(callback.bind(null, instance));
	  }
	}
	function scheduleUpdateOnFiber(root, fiber, lane) {
	  if (
	    (root === workInProgressRoot &&
	      (2 === workInProgressSuspendedReason ||
	        9 === workInProgressSuspendedReason)) ||
	    null !== root.cancelPendingCommit
	  )
	    prepareFreshStack(root, 0),
	      markRootSuspended(
	        root,
	        workInProgressRootRenderLanes,
	        workInProgressDeferredLane,
	        false
	      );
	  markRootUpdated$1(root, lane);
	  if (0 === (executionContext & 2) || root !== workInProgressRoot)
	    root === workInProgressRoot &&
	      (0 === (executionContext & 2) &&
	        (workInProgressRootInterleavedUpdatedLanes |= lane),
	      4 === workInProgressRootExitStatus &&
	        markRootSuspended(
	          root,
	          workInProgressRootRenderLanes,
	          workInProgressDeferredLane,
	          false
	        )),
	      ensureRootIsScheduled(root);
	}
	function performWorkOnRoot(root$jscomp$0, lanes, forceSync) {
	  if (0 !== (executionContext & 6)) throw Error(formatProdErrorMessage(327));
	  var shouldTimeSlice =
	      (!forceSync &&
	        0 === (lanes & 127) &&
	        0 === (lanes & root$jscomp$0.expiredLanes)) ||
	      checkIfRootIsPrerendering(root$jscomp$0, lanes),
	    exitStatus = shouldTimeSlice
	      ? renderRootConcurrent(root$jscomp$0, lanes)
	      : renderRootSync(root$jscomp$0, lanes, true),
	    renderWasConcurrent = shouldTimeSlice;
	  do {
	    if (0 === exitStatus) {
	      workInProgressRootIsPrerendering &&
	        !shouldTimeSlice &&
	        markRootSuspended(root$jscomp$0, lanes, 0, false);
	      break;
	    } else {
	      forceSync = root$jscomp$0.current.alternate;
	      if (
	        renderWasConcurrent &&
	        !isRenderConsistentWithExternalStores(forceSync)
	      ) {
	        exitStatus = renderRootSync(root$jscomp$0, lanes, false);
	        renderWasConcurrent = false;
	        continue;
	      }
	      if (2 === exitStatus) {
	        renderWasConcurrent = lanes;
	        if (root$jscomp$0.errorRecoveryDisabledLanes & renderWasConcurrent)
	          var JSCompiler_inline_result = 0;
	        else
	          (JSCompiler_inline_result = root$jscomp$0.pendingLanes & -536870913),
	            (JSCompiler_inline_result =
	              0 !== JSCompiler_inline_result
	                ? JSCompiler_inline_result
	                : JSCompiler_inline_result & 536870912
	                  ? 536870912
	                  : 0);
	        if (0 !== JSCompiler_inline_result) {
	          lanes = JSCompiler_inline_result;
	          a: {
	            var root = root$jscomp$0;
	            exitStatus = workInProgressRootConcurrentErrors;
	            var wasRootDehydrated = root.current.memoizedState.isDehydrated;
	            wasRootDehydrated &&
	              (prepareFreshStack(root, JSCompiler_inline_result).flags |= 256);
	            JSCompiler_inline_result = renderRootSync(
	              root,
	              JSCompiler_inline_result,
	              false
	            );
	            if (
	              2 !== JSCompiler_inline_result &&
	              6 !== JSCompiler_inline_result
	            ) {
	              if (
	                workInProgressRootDidAttachPingListener &&
	                !wasRootDehydrated
	              ) {
	                root.errorRecoveryDisabledLanes |= renderWasConcurrent;
	                workInProgressRootInterleavedUpdatedLanes |=
	                  renderWasConcurrent;
	                exitStatus = 4;
	                break a;
	              }
	              renderWasConcurrent = workInProgressRootRecoverableErrors;
	              workInProgressRootRecoverableErrors = exitStatus;
	              null !== renderWasConcurrent &&
	                (null === workInProgressRootRecoverableErrors
	                  ? (workInProgressRootRecoverableErrors = renderWasConcurrent)
	                  : workInProgressRootRecoverableErrors.push.apply(
	                      workInProgressRootRecoverableErrors,
	                      renderWasConcurrent
	                    ));
	            }
	            exitStatus = JSCompiler_inline_result;
	          }
	          renderWasConcurrent = false;
	          if (2 !== exitStatus) continue;
	        }
	      }
	      if (1 === exitStatus) {
	        prepareFreshStack(root$jscomp$0, 0);
	        markRootSuspended(root$jscomp$0, lanes, 0, true);
	        break;
	      }
	      a: {
	        shouldTimeSlice = root$jscomp$0;
	        renderWasConcurrent = exitStatus;
	        switch (renderWasConcurrent) {
	          case 0:
	          case 1:
	            throw Error(formatProdErrorMessage(345));
	          case 4:
	            if ((lanes & 4194048) !== lanes && (lanes & 62914560) !== lanes)
	              break;
	          case 6:
	            markRootSuspended(
	              shouldTimeSlice,
	              lanes,
	              workInProgressDeferredLane,
	              !workInProgressRootDidSkipSuspendedSiblings
	            );
	            break a;
	          case 2:
	            workInProgressRootRecoverableErrors = null;
	            break;
	          case 3:
	          case 5:
	            break;
	          default:
	            throw Error(formatProdErrorMessage(329));
	        }
	        if (
	          (lanes & 62914560) === lanes &&
	          ((exitStatus = globalMostRecentFallbackTime + 300 - now()),
	          10 < exitStatus)
	        ) {
	          markRootSuspended(
	            shouldTimeSlice,
	            lanes,
	            workInProgressDeferredLane,
	            !workInProgressRootDidSkipSuspendedSiblings
	          );
	          if (0 !== getNextLanes(shouldTimeSlice, 0, true)) break a;
	          pendingEffectsLanes = lanes;
	          shouldTimeSlice.timeoutHandle = scheduleTimeout(
	            completeRootWhenReady.bind(
	              null,
	              shouldTimeSlice,
	              forceSync,
	              workInProgressRootRecoverableErrors,
	              workInProgressTransitions,
	              workInProgressRootDidIncludeRecursiveRenderUpdate,
	              lanes,
	              workInProgressDeferredLane,
	              workInProgressRootInterleavedUpdatedLanes,
	              workInProgressSuspendedRetryLanes,
	              workInProgressRootDidSkipSuspendedSiblings,
	              renderWasConcurrent,
	              "Throttled",
	              -0,
	              0
	            ),
	            exitStatus
	          );
	          break a;
	        }
	        completeRootWhenReady(
	          shouldTimeSlice,
	          forceSync,
	          workInProgressRootRecoverableErrors,
	          workInProgressTransitions,
	          workInProgressRootDidIncludeRecursiveRenderUpdate,
	          lanes,
	          workInProgressDeferredLane,
	          workInProgressRootInterleavedUpdatedLanes,
	          workInProgressSuspendedRetryLanes,
	          workInProgressRootDidSkipSuspendedSiblings,
	          renderWasConcurrent,
	          null,
	          -0,
	          0
	        );
	      }
	    }
	    break;
	  } while (1);
	  ensureRootIsScheduled(root$jscomp$0);
	}
	function completeRootWhenReady(
	  root,
	  finishedWork,
	  recoverableErrors,
	  transitions,
	  didIncludeRenderPhaseUpdate,
	  lanes,
	  spawnedLane,
	  updatedLanes,
	  suspendedRetryLanes,
	  didSkipSuspendedSiblings,
	  exitStatus,
	  suspendedCommitReason,
	  completedRenderStartTime,
	  completedRenderEndTime
	) {
	  root.timeoutHandle = -1;
	  var subtreeFlags = finishedWork.subtreeFlags,
	    isViewTransitionEligible = (lanes & 335544064) === lanes;
	  suspendedCommitReason = null;
	  if (
	    isViewTransitionEligible ||
	    subtreeFlags & 8192 ||
	    16785408 === (subtreeFlags & 16785408)
	  )
	    if (
	      ((suspendedCommitReason = {
	        stylesheets: null,
	        count: 0,
	        imgCount: 0,
	        imgBytes: 0,
	        suspenseyImages: [],
	        waitingForImages: true,
	        waitingForViewTransition: false,
	        unsuspend: noop$1
	      }),
	      (appearingViewTransitions = null),
	      accumulateSuspenseyCommitOnFiber(
	        finishedWork,
	        lanes,
	        suspendedCommitReason
	      ),
	      isViewTransitionEligible &&
	        ((subtreeFlags = suspendedCommitReason),
	        (isViewTransitionEligible = root.containerInfo),
	        (isViewTransitionEligible = (
	          9 === isViewTransitionEligible.nodeType
	            ? isViewTransitionEligible
	            : isViewTransitionEligible.ownerDocument
	        ).__reactViewTransition),
	        null != isViewTransitionEligible &&
	          (subtreeFlags.count++,
	          (subtreeFlags.waitingForViewTransition = true),
	          (subtreeFlags = onUnsuspend.bind(subtreeFlags)),
	          isViewTransitionEligible.finished.then(subtreeFlags, subtreeFlags))),
	      (subtreeFlags =
	        (lanes & 62914560) === lanes
	          ? globalMostRecentFallbackTime - now()
	          : (lanes & 4194048) === lanes
	            ? globalMostRecentTransitionTime - now()
	            : 0),
	      (subtreeFlags = waitForCommitToBeReady(
	        suspendedCommitReason,
	        subtreeFlags
	      )),
	      null !== subtreeFlags)
	    ) {
	      pendingEffectsLanes = lanes;
	      root.cancelPendingCommit = subtreeFlags(
	        completeRoot.bind(
	          null,
	          root,
	          finishedWork,
	          lanes,
	          recoverableErrors,
	          transitions,
	          didIncludeRenderPhaseUpdate,
	          spawnedLane,
	          updatedLanes,
	          suspendedRetryLanes,
	          didSkipSuspendedSiblings,
	          exitStatus,
	          suspendedCommitReason,
	          null,
	          completedRenderStartTime,
	          completedRenderEndTime
	        )
	      );
	      markRootSuspended(root, lanes, spawnedLane, !didSkipSuspendedSiblings);
	      return;
	    }
	  completeRoot(
	    root,
	    finishedWork,
	    lanes,
	    recoverableErrors,
	    transitions,
	    didIncludeRenderPhaseUpdate,
	    spawnedLane,
	    updatedLanes,
	    suspendedRetryLanes,
	    didSkipSuspendedSiblings,
	    exitStatus,
	    suspendedCommitReason
	  );
	}
	function isRenderConsistentWithExternalStores(finishedWork) {
	  for (var node = finishedWork; ; ) {
	    var tag = node.tag;
	    if (
	      (0 === tag || 11 === tag || 15 === tag) &&
	      node.flags & 16384 &&
	      ((tag = node.updateQueue),
	      null !== tag && ((tag = tag.stores), null !== tag))
	    )
	      for (var i = 0; i < tag.length; i++) {
	        var check = tag[i],
	          getSnapshot = check.getSnapshot;
	        check = check.value;
	        try {
	          if (!objectIs(getSnapshot(), check)) return !1;
	        } catch (error) {
	          return false;
	        }
	      }
	    tag = node.child;
	    if (node.subtreeFlags & 16384 && null !== tag)
	      (tag.return = node), (node = tag);
	    else {
	      if (node === finishedWork) break;
	      for (; null === node.sibling; ) {
	        if (null === node.return || node.return === finishedWork) return true;
	        node = node.return;
	      }
	      node.sibling.return = node.return;
	      node = node.sibling;
	    }
	  }
	  return true;
	}
	function markRootSuspended(
	  root,
	  suspendedLanes,
	  spawnedLane,
	  didAttemptEntireTree
	) {
	  suspendedLanes = getEntangledLanes(root, suspendedLanes);
	  suspendedLanes &= ~workInProgressRootPingedLanes;
	  suspendedLanes &= ~workInProgressRootInterleavedUpdatedLanes;
	  root.suspendedLanes |= suspendedLanes;
	  root.pingedLanes &= ~suspendedLanes;
	  didAttemptEntireTree && (root.warmLanes |= suspendedLanes);
	  didAttemptEntireTree = root.expirationTimes;
	  for (var lanes = suspendedLanes; 0 < lanes; ) {
	    var index$6 = 31 - clz32(lanes),
	      lane = 1 << index$6;
	    didAttemptEntireTree[index$6] = -1;
	    lanes &= ~lane;
	  }
	  0 !== spawnedLane &&
	    markSpawnedDeferredLane(root, spawnedLane, suspendedLanes);
	}
	function flushSyncWork$1() {
	  return 0 === (executionContext & 6)
	    ? (flushSyncWorkAcrossRoots_impl(0), false)
	    : true;
	}
	function resetWorkInProgressStack() {
	  if (null !== workInProgress) {
	    if (0 === workInProgressSuspendedReason)
	      var interruptedWork = workInProgress.return;
	    else
	      (interruptedWork = workInProgress),
	        (lastContextDependency = currentlyRenderingFiber$1 = null),
	        resetHooksOnUnwind(interruptedWork),
	        (thenableState$1 = null),
	        (thenableIndexCounter$1 = 0),
	        (interruptedWork = workInProgress);
	    for (; null !== interruptedWork; )
	      unwindInterruptedWork(interruptedWork.alternate, interruptedWork),
	        (interruptedWork = interruptedWork.return);
	    workInProgress = null;
	  }
	}
	function prepareFreshStack(root, lanes) {
	  var timeoutHandle = root.timeoutHandle;
	  -1 !== timeoutHandle &&
	    ((root.timeoutHandle = -1), cancelTimeout(timeoutHandle));
	  timeoutHandle = root.cancelPendingCommit;
	  null !== timeoutHandle &&
	    ((root.cancelPendingCommit = null), timeoutHandle());
	  pendingEffectsLanes = 0;
	  resetWorkInProgressStack();
	  workInProgressRoot = root;
	  workInProgress = timeoutHandle = createWorkInProgress(root.current, null);
	  workInProgressRootRenderLanes = lanes;
	  workInProgressSuspendedReason = 0;
	  workInProgressThrownValue = null;
	  workInProgressRootDidSkipSuspendedSiblings = false;
	  workInProgressRootIsPrerendering = checkIfRootIsPrerendering(root, lanes);
	  workInProgressRootDidAttachPingListener = false;
	  workInProgressSuspendedRetryLanes =
	    workInProgressDeferredLane =
	    workInProgressRootPingedLanes =
	    workInProgressRootInterleavedUpdatedLanes =
	    workInProgressRootSkippedLanes =
	    workInProgressRootExitStatus =
	      0;
	  workInProgressRootRecoverableErrors = workInProgressRootConcurrentErrors =
	    null;
	  workInProgressRootDidIncludeRecursiveRenderUpdate = false;
	  entangledRenderLanes = getEntangledLanes(root, lanes);
	  finishQueueingConcurrentUpdates();
	  return timeoutHandle;
	}
	function handleThrow(root, thrownValue) {
	  currentlyRenderingFiber = null;
	  ReactSharedInternals.H = ContextOnlyDispatcher;
	  thrownValue === SuspenseException || thrownValue === SuspenseActionException
	    ? ((thrownValue = getSuspendedThenable()),
	      (workInProgressSuspendedReason = 3))
	    : thrownValue === SuspenseyCommitException
	      ? ((thrownValue = getSuspendedThenable()),
	        (workInProgressSuspendedReason = 4))
	      : (workInProgressSuspendedReason =
	          thrownValue === SelectiveHydrationException
	            ? 8
	            : null !== thrownValue &&
	                "object" === typeof thrownValue &&
	                "function" === typeof thrownValue.then
	              ? 6
	              : 1);
	  workInProgressThrownValue = thrownValue;
	  null === workInProgress &&
	    ((workInProgressRootExitStatus = 1),
	    logUncaughtError(
	      root,
	      createCapturedValueAtFiber(thrownValue, root.current)
	    ));
	}
	function shouldRemainOnPreviousScreen() {
	  var handler = suspenseHandlerStackCursor.current;
	  return null === handler
	    ? true
	    : (workInProgressRootRenderLanes & 4194048) ===
	        workInProgressRootRenderLanes
	      ? null === shellBoundary
	        ? true
	        : false
	      : (workInProgressRootRenderLanes & 62914560) ===
	            workInProgressRootRenderLanes ||
	          0 !== (workInProgressRootRenderLanes & 536870912)
	        ? handler === shellBoundary
	        : false;
	}
	function pushDispatcher() {
	  var prevDispatcher = ReactSharedInternals.H;
	  ReactSharedInternals.H = ContextOnlyDispatcher;
	  return null === prevDispatcher ? ContextOnlyDispatcher : prevDispatcher;
	}
	function pushAsyncDispatcher() {
	  var prevAsyncDispatcher = ReactSharedInternals.A;
	  ReactSharedInternals.A = DefaultAsyncDispatcher;
	  return prevAsyncDispatcher;
	}
	function renderDidSuspendDelayIfPossible() {
	  workInProgressRootExitStatus = 4;
	  workInProgressRootDidSkipSuspendedSiblings ||
	    ((workInProgressRootRenderLanes & 4194048) !==
	      workInProgressRootRenderLanes &&
	      null !== suspenseHandlerStackCursor.current) ||
	    (workInProgressRootIsPrerendering = true);
	  (0 === (workInProgressRootSkippedLanes & 134217727) &&
	    0 === (workInProgressRootInterleavedUpdatedLanes & 134217727)) ||
	    null === workInProgressRoot ||
	    markRootSuspended(
	      workInProgressRoot,
	      workInProgressRootRenderLanes,
	      workInProgressDeferredLane,
	      false
	    );
	}
	function renderRootSync(root, lanes, shouldYieldForPrerendering) {
	  var prevExecutionContext = executionContext;
	  executionContext |= 2;
	  var prevDispatcher = pushDispatcher(),
	    prevAsyncDispatcher = pushAsyncDispatcher();
	  if (workInProgressRoot !== root || workInProgressRootRenderLanes !== lanes)
	    (workInProgressTransitions = null), prepareFreshStack(root, lanes);
	  lanes = false;
	  var exitStatus = workInProgressRootExitStatus;
	  a: do
	    try {
	      if (0 !== workInProgressSuspendedReason && null !== workInProgress) {
	        var unitOfWork = workInProgress,
	          thrownValue = workInProgressThrownValue;
	        switch (workInProgressSuspendedReason) {
	          case 8:
	            resetWorkInProgressStack();
	            exitStatus = 6;
	            break a;
	          case 3:
	          case 2:
	          case 9:
	          case 6:
	            null === suspenseHandlerStackCursor.current && (lanes = !0);
	            var reason = workInProgressSuspendedReason;
	            workInProgressSuspendedReason = 0;
	            workInProgressThrownValue = null;
	            throwAndUnwindWorkLoop(root, unitOfWork, thrownValue, reason);
	            if (
	              shouldYieldForPrerendering &&
	              workInProgressRootIsPrerendering
	            ) {
	              exitStatus = 0;
	              break a;
	            }
	            break;
	          default:
	            (reason = workInProgressSuspendedReason),
	              (workInProgressSuspendedReason = 0),
	              (workInProgressThrownValue = null),
	              throwAndUnwindWorkLoop(root, unitOfWork, thrownValue, reason);
	        }
	      }
	      workLoopSync();
	      exitStatus = workInProgressRootExitStatus;
	      break;
	    } catch (thrownValue$184) {
	      handleThrow(root, thrownValue$184);
	    }
	  while (1);
	  lanes && root.shellSuspendCounter++;
	  lastContextDependency = currentlyRenderingFiber$1 = null;
	  executionContext = prevExecutionContext;
	  ReactSharedInternals.H = prevDispatcher;
	  ReactSharedInternals.A = prevAsyncDispatcher;
	  null === workInProgress &&
	    ((workInProgressRoot = null),
	    (workInProgressRootRenderLanes = 0),
	    finishQueueingConcurrentUpdates());
	  return exitStatus;
	}
	function workLoopSync() {
	  for (; null !== workInProgress; ) performUnitOfWork(workInProgress);
	}
	function renderRootConcurrent(root, lanes) {
	  var prevExecutionContext = executionContext;
	  executionContext |= 2;
	  var prevDispatcher = pushDispatcher(),
	    prevAsyncDispatcher = pushAsyncDispatcher();
	  workInProgressRoot !== root || workInProgressRootRenderLanes !== lanes
	    ? ((workInProgressTransitions = null),
	      (workInProgressRootRenderTargetTime = now() + 500),
	      prepareFreshStack(root, lanes))
	    : (workInProgressRootIsPrerendering = checkIfRootIsPrerendering(
	        root,
	        lanes
	      ));
	  a: do
	    try {
	      if (0 !== workInProgressSuspendedReason && null !== workInProgress) {
	        lanes = workInProgress;
	        var thrownValue = workInProgressThrownValue;
	        b: switch (workInProgressSuspendedReason) {
	          case 1:
	            workInProgressSuspendedReason = 0;
	            workInProgressThrownValue = null;
	            throwAndUnwindWorkLoop(root, lanes, thrownValue, 1);
	            break;
	          case 2:
	          case 9:
	            if (isThenableResolved(thrownValue)) {
	              workInProgressSuspendedReason = 0;
	              workInProgressThrownValue = null;
	              replaySuspendedUnitOfWork(lanes);
	              break;
	            }
	            lanes = function () {
	              (2 !== workInProgressSuspendedReason &&
	                9 !== workInProgressSuspendedReason) ||
	                workInProgressRoot !== root ||
	                (workInProgressSuspendedReason = 7);
	              ensureRootIsScheduled(root);
	            };
	            thrownValue.then(lanes, lanes);
	            break a;
	          case 3:
	            workInProgressSuspendedReason = 7;
	            break a;
	          case 4:
	            workInProgressSuspendedReason = 5;
	            break a;
	          case 7:
	            isThenableResolved(thrownValue)
	              ? ((workInProgressSuspendedReason = 0),
	                (workInProgressThrownValue = null),
	                replaySuspendedUnitOfWork(lanes))
	              : ((workInProgressSuspendedReason = 0),
	                (workInProgressThrownValue = null),
	                throwAndUnwindWorkLoop(root, lanes, thrownValue, 7));
	            break;
	          case 5:
	            var resource = null;
	            switch (workInProgress.tag) {
	              case 26:
	                resource = workInProgress.memoizedState;
	              case 5:
	              case 27:
	                var hostFiber = workInProgress;
	                if (
	                  resource
	                    ? preloadResource(resource)
	                    : hostFiber.stateNode.complete
	                ) {
	                  workInProgressSuspendedReason = 0;
	                  workInProgressThrownValue = null;
	                  var sibling = hostFiber.sibling;
	                  if (null !== sibling) workInProgress = sibling;
	                  else {
	                    var returnFiber = hostFiber.return;
	                    null !== returnFiber
	                      ? ((workInProgress = returnFiber),
	                        completeUnitOfWork(returnFiber))
	                      : (workInProgress = null);
	                  }
	                  break b;
	                }
	            }
	            workInProgressSuspendedReason = 0;
	            workInProgressThrownValue = null;
	            throwAndUnwindWorkLoop(root, lanes, thrownValue, 5);
	            break;
	          case 6:
	            workInProgressSuspendedReason = 0;
	            workInProgressThrownValue = null;
	            throwAndUnwindWorkLoop(root, lanes, thrownValue, 6);
	            break;
	          case 8:
	            resetWorkInProgressStack();
	            workInProgressRootExitStatus = 6;
	            break a;
	          default:
	            throw Error(formatProdErrorMessage(462));
	        }
	      }
	      workLoopConcurrentByScheduler();
	      break;
	    } catch (thrownValue$186) {
	      handleThrow(root, thrownValue$186);
	    }
	  while (1);
	  lastContextDependency = currentlyRenderingFiber$1 = null;
	  ReactSharedInternals.H = prevDispatcher;
	  ReactSharedInternals.A = prevAsyncDispatcher;
	  executionContext = prevExecutionContext;
	  if (null !== workInProgress) return 0;
	  workInProgressRoot = null;
	  workInProgressRootRenderLanes = 0;
	  finishQueueingConcurrentUpdates();
	  return workInProgressRootExitStatus;
	}
	function workLoopConcurrentByScheduler() {
	  for (; null !== workInProgress && !shouldYield(); )
	    performUnitOfWork(workInProgress);
	}
	function performUnitOfWork(unitOfWork) {
	  var next = beginWork(unitOfWork.alternate, unitOfWork, entangledRenderLanes);
	  unitOfWork.memoizedProps = unitOfWork.pendingProps;
	  null === next ? completeUnitOfWork(unitOfWork) : (workInProgress = next);
	}
	function replaySuspendedUnitOfWork(unitOfWork) {
	  var next = unitOfWork;
	  var current = next.alternate;
	  switch (next.tag) {
	    case 15:
	    case 0:
	      next = replayFunctionComponent(
	        current,
	        next,
	        next.pendingProps,
	        next.type,
	        void 0,
	        workInProgressRootRenderLanes
	      );
	      break;
	    case 11:
	      next = replayFunctionComponent(
	        current,
	        next,
	        next.pendingProps,
	        next.type.render,
	        next.ref,
	        workInProgressRootRenderLanes
	      );
	      break;
	    case 5:
	      resetHooksOnUnwind(next);
	      var fiber = next;
	      fiber === hydrationParentFiber &&
	        (isHydrating
	          ? (popToNextHostParent(fiber),
	            5 === fiber.tag &&
	              null != fiber.stateNode &&
	              (nextHydratableInstance = fiber.stateNode))
	          : (popToNextHostParent(fiber), (isHydrating = true)));
	    default:
	      unwindInterruptedWork(current, next),
	        (next = workInProgress =
	          resetWorkInProgress(next, entangledRenderLanes)),
	        (next = beginWork(current, next, entangledRenderLanes));
	  }
	  unitOfWork.memoizedProps = unitOfWork.pendingProps;
	  null === next ? completeUnitOfWork(unitOfWork) : (workInProgress = next);
	}
	function throwAndUnwindWorkLoop(
	  root,
	  unitOfWork,
	  thrownValue,
	  suspendedReason
	) {
	  lastContextDependency = currentlyRenderingFiber$1 = null;
	  resetHooksOnUnwind(unitOfWork);
	  thenableState$1 = null;
	  thenableIndexCounter$1 = 0;
	  var returnFiber = unitOfWork.return;
	  try {
	    if (
	      throwException(
	        root,
	        returnFiber,
	        unitOfWork,
	        thrownValue,
	        workInProgressRootRenderLanes
	      )
	    ) {
	      workInProgressRootExitStatus = 1;
	      logUncaughtError(
	        root,
	        createCapturedValueAtFiber(thrownValue, root.current)
	      );
	      workInProgress = null;
	      return;
	    }
	  } catch (error) {
	    if (null !== returnFiber) throw ((workInProgress = returnFiber), error);
	    workInProgressRootExitStatus = 1;
	    logUncaughtError(
	      root,
	      createCapturedValueAtFiber(thrownValue, root.current)
	    );
	    workInProgress = null;
	    return;
	  }
	  if (unitOfWork.flags & 32768) {
	    if (isHydrating || 1 === suspendedReason) root = true;
	    else if (
	      workInProgressRootIsPrerendering ||
	      0 !== (workInProgressRootRenderLanes & 536870912)
	    )
	      root = false;
	    else if (
	      ((workInProgressRootDidSkipSuspendedSiblings = root = true),
	      2 === suspendedReason ||
	        9 === suspendedReason ||
	        3 === suspendedReason ||
	        6 === suspendedReason)
	    )
	      (suspendedReason = suspenseHandlerStackCursor.current),
	        null !== suspendedReason &&
	          13 === suspendedReason.tag &&
	          (suspendedReason.flags |= 16384);
	    unwindUnitOfWork(unitOfWork, root);
	  } else completeUnitOfWork(unitOfWork);
	}
	function completeUnitOfWork(unitOfWork) {
	  var completedWork = unitOfWork;
	  do {
	    if (0 !== (completedWork.flags & 32768)) {
	      unwindUnitOfWork(
	        completedWork,
	        workInProgressRootDidSkipSuspendedSiblings
	      );
	      return;
	    }
	    unitOfWork = completedWork.return;
	    var next = completeWork(
	      completedWork.alternate,
	      completedWork,
	      entangledRenderLanes
	    );
	    if (null !== next) {
	      workInProgress = next;
	      return;
	    }
	    completedWork = completedWork.sibling;
	    if (null !== completedWork) {
	      workInProgress = completedWork;
	      return;
	    }
	    workInProgress = completedWork = unitOfWork;
	  } while (null !== completedWork);
	  0 === workInProgressRootExitStatus && (workInProgressRootExitStatus = 5);
	}
	function unwindUnitOfWork(unitOfWork, skipSiblings) {
	  do {
	    var next = unwindWork(unitOfWork.alternate, unitOfWork);
	    if (null !== next) {
	      next.flags &= 32767;
	      workInProgress = next;
	      return;
	    }
	    next = unitOfWork.return;
	    null !== next &&
	      ((next.flags |= 32768), (next.subtreeFlags = 0), (next.deletions = null));
	    if (
	      !skipSiblings &&
	      ((unitOfWork = unitOfWork.sibling), null !== unitOfWork)
	    ) {
	      workInProgress = unitOfWork;
	      return;
	    }
	    workInProgress = unitOfWork = next;
	  } while (null !== unitOfWork);
	  workInProgressRootExitStatus = 6;
	  workInProgress = null;
	}
	function completeRoot(
	  root,
	  finishedWork,
	  lanes,
	  recoverableErrors,
	  transitions,
	  didIncludeRenderPhaseUpdate,
	  spawnedLane,
	  updatedLanes,
	  suspendedRetryLanes,
	  didSkipSuspendedSiblings,
	  exitStatus,
	  suspendedState
	) {
	  root.cancelPendingCommit = null;
	  do flushPendingEffects();
	  while (0 !== pendingEffectsStatus);
	  if (0 !== (executionContext & 6)) throw Error(formatProdErrorMessage(327));
	  if (null !== finishedWork) {
	    if (finishedWork === root.current) throw Error(formatProdErrorMessage(177));
	    root === workInProgressRoot &&
	      ((workInProgress = workInProgressRoot = null),
	      (workInProgressRootRenderLanes = 0));
	    pendingFinishedWork = finishedWork;
	    pendingEffectsRoot = root;
	    pendingEffectsLanes = lanes;
	    pendingPassiveTransitions = transitions;
	    pendingRecoverableErrors = recoverableErrors;
	    commitRoot(
	      root,
	      finishedWork,
	      lanes,
	      spawnedLane,
	      updatedLanes,
	      suspendedRetryLanes,
	      suspendedState
	    );
	  }
	}
	function commitRoot(
	  root,
	  finishedWork,
	  lanes,
	  spawnedLane,
	  updatedLanes,
	  suspendedRetryLanes,
	  suspendedState
	) {
	  var remainingLanes = finishedWork.lanes | finishedWork.childLanes;
	  pendingEffectsRemainingLanes = remainingLanes;
	  remainingLanes |= concurrentlyUpdatedLanes;
	  markRootFinished(
	    root,
	    lanes,
	    remainingLanes,
	    spawnedLane,
	    updatedLanes,
	    suspendedRetryLanes
	  );
	  pendingViewTransitionEvents = null;
	  (lanes & 335544064) === lanes
	    ? ((pendingTransitionTypes = claimQueuedTransitionTypes(root)),
	      (spawnedLane = 10262))
	    : ((pendingTransitionTypes = null), (spawnedLane = 10256));
	  0 !== (finishedWork.subtreeFlags & spawnedLane) ||
	  0 !== (finishedWork.flags & spawnedLane)
	    ? ((root.callbackNode = null),
	      (root.callbackPriority = 0),
	      scheduleCallback$1(NormalPriority$1, function () {
	        flushPassiveEffects();
	        return null;
	      }))
	    : ((root.callbackNode = null), (root.callbackPriority = 0));
	  shouldStartViewTransition = false;
	  spawnedLane = 0 !== (finishedWork.flags & 13878);
	  if (0 !== (finishedWork.subtreeFlags & 13878) || spawnedLane) {
	    spawnedLane = ReactSharedInternals.T;
	    ReactSharedInternals.T = null;
	    updatedLanes = ReactDOMSharedInternals.p;
	    ReactDOMSharedInternals.p = 2;
	    suspendedRetryLanes = executionContext;
	    executionContext |= 4;
	    try {
	      commitBeforeMutationEffects(root, finishedWork, lanes);
	    } finally {
	      (executionContext = suspendedRetryLanes),
	        (ReactDOMSharedInternals.p = updatedLanes),
	        (ReactSharedInternals.T = spawnedLane);
	    }
	  }
	  pendingEffectsStatus = 1;
	  shouldStartViewTransition
	    ? (pendingViewTransition = startViewTransition(
	        suspendedState,
	        root.containerInfo,
	        pendingTransitionTypes,
	        flushMutationEffects,
	        flushLayoutEffects,
	        flushAfterMutationEffects,
	        flushSpawnedWork,
	        flushPassiveEffects,
	        reportViewTransitionError))
	    : (flushMutationEffects(), flushLayoutEffects(), flushSpawnedWork());
	}
	function reportViewTransitionError(error) {
	  if (0 !== pendingEffectsStatus) {
	    var onRecoverableError = pendingEffectsRoot.onRecoverableError;
	    onRecoverableError(error, { componentStack: null });
	  }
	}
	function flushAfterMutationEffects() {
	  3 === pendingEffectsStatus &&
	    ((pendingEffectsStatus = 0),
	    commitAfterMutationEffectsOnFiber(pendingFinishedWork, pendingEffectsRoot),
	    (pendingEffectsStatus = 4));
	}
	function flushMutationEffects() {
	  if (1 === pendingEffectsStatus) {
	    pendingEffectsStatus = 0;
	    var root = pendingEffectsRoot,
	      finishedWork = pendingFinishedWork,
	      lanes = pendingEffectsLanes,
	      rootMutationHasEffect = 0 !== (finishedWork.flags & 13878);
	    if (0 !== (finishedWork.subtreeFlags & 13878) || rootMutationHasEffect) {
	      rootMutationHasEffect = ReactSharedInternals.T;
	      ReactSharedInternals.T = null;
	      var previousPriority = ReactDOMSharedInternals.p;
	      ReactDOMSharedInternals.p = 2;
	      var prevExecutionContext = executionContext;
	      executionContext |= 4;
	      try {
	        inUpdateViewTransition = rootViewTransitionAffected = !1;
	        commitMutationEffectsOnFiber(finishedWork, root, lanes);
	        lanes = selectionInformation;
	        var curFocusedElem = getActiveElementDeep(root.containerInfo),
	          priorFocusedElem = lanes.focusedElem,
	          priorSelectionRange = lanes.selectionRange;
	        if (
	          curFocusedElem !== priorFocusedElem &&
	          priorFocusedElem &&
	          priorFocusedElem.ownerDocument &&
	          containsNode(
	            priorFocusedElem.ownerDocument.documentElement,
	            priorFocusedElem
	          )
	        ) {
	          if (
	            null !== priorSelectionRange &&
	            hasSelectionCapabilities(priorFocusedElem)
	          ) {
	            var start = priorSelectionRange.start,
	              end = priorSelectionRange.end;
	            void 0 === end && (end = start);
	            if ("selectionStart" in priorFocusedElem)
	              (priorFocusedElem.selectionStart = start),
	                (priorFocusedElem.selectionEnd = Math.min(
	                  end,
	                  priorFocusedElem.value.length
	                ));
	            else {
	              var doc = priorFocusedElem.ownerDocument || document,
	                win = (doc && doc.defaultView) || window;
	              if (win.getSelection) {
	                var selection = win.getSelection(),
	                  length = priorFocusedElem.textContent.length,
	                  start$jscomp$0 = Math.min(priorSelectionRange.start, length),
	                  end$jscomp$0 =
	                    void 0 === priorSelectionRange.end
	                      ? start$jscomp$0
	                      : Math.min(priorSelectionRange.end, length);
	                !selection.extend &&
	                  start$jscomp$0 > end$jscomp$0 &&
	                  ((curFocusedElem = end$jscomp$0),
	                  (end$jscomp$0 = start$jscomp$0),
	                  (start$jscomp$0 = curFocusedElem));
	                var startMarker = getNodeForCharacterOffset(
	                    priorFocusedElem,
	                    start$jscomp$0
	                  ),
	                  endMarker = getNodeForCharacterOffset(
	                    priorFocusedElem,
	                    end$jscomp$0
	                  );
	                if (
	                  startMarker &&
	                  endMarker &&
	                  (1 !== selection.rangeCount ||
	                    selection.anchorNode !== startMarker.node ||
	                    selection.anchorOffset !== startMarker.offset ||
	                    selection.focusNode !== endMarker.node ||
	                    selection.focusOffset !== endMarker.offset)
	                ) {
	                  var range = doc.createRange();
	                  range.setStart(startMarker.node, startMarker.offset);
	                  selection.removeAllRanges();
	                  start$jscomp$0 > end$jscomp$0
	                    ? (selection.addRange(range),
	                      selection.extend(endMarker.node, endMarker.offset))
	                    : (range.setEnd(endMarker.node, endMarker.offset),
	                      selection.addRange(range));
	                }
	              }
	            }
	          }
	          doc = [];
	          for (
	            selection = priorFocusedElem;
	            (selection = selection.parentNode);

	          )
	            1 === selection.nodeType &&
	              doc.push({
	                element: selection,
	                left: selection.scrollLeft,
	                top: selection.scrollTop
	              });
	          "function" === typeof priorFocusedElem.focus &&
	            priorFocusedElem.focus();
	          for (
	            priorFocusedElem = 0;
	            priorFocusedElem < doc.length;
	            priorFocusedElem++
	          ) {
	            var info = doc[priorFocusedElem];
	            info.element.scrollLeft = info.left;
	            info.element.scrollTop = info.top;
	          }
	        }
	        _enabled = !!eventsEnabled;
	        selectionInformation = eventsEnabled = null;
	      } finally {
	        (executionContext = prevExecutionContext),
	          (ReactDOMSharedInternals.p = previousPriority),
	          (ReactSharedInternals.T = rootMutationHasEffect);
	      }
	    }
	    root.current = finishedWork;
	    pendingEffectsStatus = 2;
	  }
	}
	function flushLayoutEffects() {
	  if (2 === pendingEffectsStatus) {
	    pendingEffectsStatus = 0;
	    var root = pendingEffectsRoot,
	      finishedWork = pendingFinishedWork,
	      rootHasLayoutEffect = 0 !== (finishedWork.flags & 8772);
	    if (0 !== (finishedWork.subtreeFlags & 8772) || rootHasLayoutEffect) {
	      rootHasLayoutEffect = ReactSharedInternals.T;
	      ReactSharedInternals.T = null;
	      var previousPriority = ReactDOMSharedInternals.p;
	      ReactDOMSharedInternals.p = 2;
	      var prevExecutionContext = executionContext;
	      executionContext |= 4;
	      try {
	        commitLayoutEffectOnFiber(root, finishedWork.alternate, finishedWork);
	      } finally {
	        (executionContext = prevExecutionContext),
	          (ReactDOMSharedInternals.p = previousPriority),
	          (ReactSharedInternals.T = rootHasLayoutEffect);
	      }
	    }
	    pendingEffectsStatus = 3;
	  }
	}
	function flushSpawnedWork() {
	  if (4 === pendingEffectsStatus || 3 === pendingEffectsStatus) {
	    pendingEffectsStatus = 0;
	    var committedViewTransition = pendingViewTransition;
	    pendingViewTransition = null;
	    requestPaint();
	    var root = pendingEffectsRoot,
	      finishedWork = pendingFinishedWork,
	      lanes = pendingEffectsLanes,
	      recoverableErrors = pendingRecoverableErrors,
	      passiveSubtreeMask = (lanes & 335544064) === lanes ? 10262 : 10256;
	    0 !== (finishedWork.subtreeFlags & passiveSubtreeMask) ||
	    0 !== (finishedWork.flags & passiveSubtreeMask)
	      ? (pendingEffectsStatus = 5)
	      : ((pendingEffectsStatus = 0),
	        (pendingFinishedWork = pendingEffectsRoot = null),
	        releaseRootPooledCache(root, root.pendingLanes));
	    passiveSubtreeMask = root.pendingLanes;
	    0 === passiveSubtreeMask && (legacyErrorBoundariesThatAlreadyFailed = null);
	    lanesToEventPriority(lanes);
	    finishedWork = finishedWork.stateNode;
	    if (injectedHook && "function" === typeof injectedHook.onCommitFiberRoot)
	      try {
	        injectedHook.onCommitFiberRoot(
	          rendererID,
	          finishedWork,
	          void 0,
	          128 === (finishedWork.current.flags & 128)
	        );
	      } catch (err) {}
	    if (null !== recoverableErrors) {
	      finishedWork = ReactSharedInternals.T;
	      passiveSubtreeMask = ReactDOMSharedInternals.p;
	      ReactDOMSharedInternals.p = 2;
	      ReactSharedInternals.T = null;
	      try {
	        for (
	          var onRecoverableError = root.onRecoverableError, i = 0;
	          i < recoverableErrors.length;
	          i++
	        ) {
	          var recoverableError = recoverableErrors[i];
	          onRecoverableError(recoverableError.value, {
	            componentStack: recoverableError.stack
	          });
	        }
	      } finally {
	        (ReactSharedInternals.T = finishedWork),
	          (ReactDOMSharedInternals.p = passiveSubtreeMask);
	      }
	    }
	    recoverableErrors = pendingViewTransitionEvents;
	    onRecoverableError = pendingTransitionTypes;
	    pendingTransitionTypes = null;
	    if (
	      null !== recoverableErrors &&
	      ((pendingViewTransitionEvents = null),
	      null === onRecoverableError && (onRecoverableError = []),
	      null !== committedViewTransition)
	    )
	      for (
	        recoverableError = 0;
	        recoverableError < recoverableErrors.length;
	        recoverableError++
	      )
	        (finishedWork = (0, recoverableErrors[recoverableError])(
	          onRecoverableError
	        )),
	          void 0 !== finishedWork &&
	            committedViewTransition.finished.finally(finishedWork);
	    0 !== (pendingEffectsLanes & 3) && flushPendingEffects();
	    ensureRootIsScheduled(root);
	    passiveSubtreeMask = root.pendingLanes;
	    0 !== (lanes & 261930) && 0 !== (passiveSubtreeMask & 42)
	      ? root === rootWithNestedUpdates
	        ? nestedUpdateCount++
	        : ((nestedUpdateCount = 0), (rootWithNestedUpdates = root))
	      : ((nestedUpdateCount = 0), (rootWithNestedUpdates = null));
	    flushSyncWorkAcrossRoots_impl(0);
	  }
	}
	function releaseRootPooledCache(root, remainingLanes) {
	  0 === (root.pooledCacheLanes &= remainingLanes) &&
	    ((remainingLanes = root.pooledCache),
	    null != remainingLanes &&
	      ((root.pooledCache = null), releaseCache(remainingLanes)));
	}
	function flushPendingEffects() {
	  null !== pendingViewTransition &&
	    (pendingViewTransition.skipTransition(), (pendingViewTransition = null));
	  flushMutationEffects();
	  flushLayoutEffects();
	  flushSpawnedWork();
	  return flushPassiveEffects();
	}
	function flushPassiveEffects() {
	  if (5 !== pendingEffectsStatus) return false;
	  var root = pendingEffectsRoot,
	    remainingLanes = pendingEffectsRemainingLanes;
	  pendingEffectsRemainingLanes = 0;
	  var renderPriority = lanesToEventPriority(pendingEffectsLanes),
	    prevTransition = ReactSharedInternals.T,
	    previousPriority = ReactDOMSharedInternals.p;
	  try {
	    ReactDOMSharedInternals.p = 32 > renderPriority ? 32 : renderPriority;
	    ReactSharedInternals.T = null;
	    renderPriority = pendingPassiveTransitions;
	    pendingPassiveTransitions = null;
	    var root$jscomp$0 = pendingEffectsRoot,
	      lanes = pendingEffectsLanes;
	    pendingEffectsStatus = 0;
	    pendingFinishedWork = pendingEffectsRoot = null;
	    pendingEffectsLanes = 0;
	    if (0 !== (executionContext & 6)) throw Error(formatProdErrorMessage(331));
	    var prevExecutionContext = executionContext;
	    executionContext |= 4;
	    commitPassiveUnmountOnFiber(root$jscomp$0.current);
	    commitPassiveMountOnFiber(
	      root$jscomp$0,
	      root$jscomp$0.current,
	      lanes,
	      renderPriority
	    );
	    executionContext = prevExecutionContext;
	    flushSyncWorkAcrossRoots_impl(0, !1);
	    if (
	      injectedHook &&
	      "function" === typeof injectedHook.onPostCommitFiberRoot
	    )
	      try {
	        injectedHook.onPostCommitFiberRoot(rendererID, root$jscomp$0);
	      } catch (err) {}
	    return !0;
	  } finally {
	    (ReactDOMSharedInternals.p = previousPriority),
	      (ReactSharedInternals.T = prevTransition),
	      releaseRootPooledCache(root, remainingLanes);
	  }
	}
	function captureCommitPhaseErrorOnRoot(rootFiber, sourceFiber, error) {
	  sourceFiber = createCapturedValueAtFiber(error, sourceFiber);
	  sourceFiber = createRootErrorUpdate(rootFiber.stateNode, sourceFiber, 2);
	  rootFiber = enqueueUpdate(rootFiber, sourceFiber, 2);
	  null !== rootFiber &&
	    (markRootUpdated$1(rootFiber, 2), ensureRootIsScheduled(rootFiber));
	}
	function captureCommitPhaseError(sourceFiber, nearestMountedAncestor, error) {
	  if (3 === sourceFiber.tag)
	    captureCommitPhaseErrorOnRoot(sourceFiber, sourceFiber, error);
	  else
	    for (; null !== nearestMountedAncestor; ) {
	      if (3 === nearestMountedAncestor.tag) {
	        captureCommitPhaseErrorOnRoot(
	          nearestMountedAncestor,
	          sourceFiber,
	          error
	        );
	        break;
	      } else if (1 === nearestMountedAncestor.tag) {
	        var instance = nearestMountedAncestor.stateNode;
	        if (
	          "function" ===
	            typeof nearestMountedAncestor.type.getDerivedStateFromError ||
	          ("function" === typeof instance.componentDidCatch &&
	            (null === legacyErrorBoundariesThatAlreadyFailed ||
	              !legacyErrorBoundariesThatAlreadyFailed.has(instance)))
	        ) {
	          sourceFiber = createCapturedValueAtFiber(error, sourceFiber);
	          error = createClassErrorUpdate(2);
	          instance = enqueueUpdate(nearestMountedAncestor, error, 2);
	          null !== instance &&
	            (initializeClassErrorUpdate(
	              error,
	              instance,
	              nearestMountedAncestor,
	              sourceFiber
	            ),
	            markRootUpdated$1(instance, 2),
	            ensureRootIsScheduled(instance));
	          break;
	        }
	      }
	      nearestMountedAncestor = nearestMountedAncestor.return;
	    }
	}
	function attachPingListener(root, wakeable, lanes) {
	  var pingCache = root.pingCache;
	  if (null === pingCache) {
	    pingCache = root.pingCache = new PossiblyWeakMap();
	    var threadIDs = new Set();
	    pingCache.set(wakeable, threadIDs);
	  } else
	    (threadIDs = pingCache.get(wakeable)),
	      void 0 === threadIDs &&
	        ((threadIDs = new Set()), pingCache.set(wakeable, threadIDs));
	  threadIDs.has(lanes) ||
	    ((workInProgressRootDidAttachPingListener = true),
	    threadIDs.add(lanes),
	    (root = pingSuspendedRoot.bind(null, root, wakeable, lanes)),
	    wakeable.then(root, root));
	}
	function pingSuspendedRoot(root, wakeable, pingedLanes) {
	  var pingCache = root.pingCache;
	  null !== pingCache && pingCache.delete(wakeable);
	  root.pingedLanes |= root.suspendedLanes & pingedLanes;
	  root.warmLanes &= ~pingedLanes;
	  workInProgressRoot === root &&
	    (workInProgressRootRenderLanes & pingedLanes) === pingedLanes &&
	    (4 === workInProgressRootExitStatus ||
	    (3 === workInProgressRootExitStatus &&
	      (workInProgressRootRenderLanes & 62914560) ===
	        workInProgressRootRenderLanes &&
	      300 > now() - globalMostRecentFallbackTime)
	      ? 0 === (executionContext & 2)
	        ? prepareFreshStack(root, 0)
	        : (workInProgressRootPingedLanes |= pingedLanes)
	      : (workInProgressRootPingedLanes |= pingedLanes),
	    workInProgressSuspendedRetryLanes === workInProgressRootRenderLanes &&
	      (workInProgressSuspendedRetryLanes = 0));
	  ensureRootIsScheduled(root);
	}
	function retryTimedOutBoundary(boundaryFiber, retryLane) {
	  0 === retryLane && (retryLane = claimNextRetryLane());
	  boundaryFiber = enqueueConcurrentRenderForLane(boundaryFiber, retryLane);
	  null !== boundaryFiber &&
	    (markRootUpdated$1(boundaryFiber, retryLane),
	    ensureRootIsScheduled(boundaryFiber));
	}
	function retryDehydratedSuspenseBoundary(boundaryFiber) {
	  var suspenseState = boundaryFiber.memoizedState,
	    retryLane = 0;
	  null !== suspenseState && (retryLane = suspenseState.retryLane);
	  retryTimedOutBoundary(boundaryFiber, retryLane);
	}
	function resolveRetryWakeable(boundaryFiber, wakeable) {
	  var retryLane = 0;
	  switch (boundaryFiber.tag) {
	    case 31:
	    case 13:
	      var retryCache = boundaryFiber.stateNode;
	      var suspenseState = boundaryFiber.memoizedState;
	      null !== suspenseState && (retryLane = suspenseState.retryLane);
	      break;
	    case 19:
	      retryCache = boundaryFiber.stateNode;
	      break;
	    case 22:
	      retryCache = boundaryFiber.stateNode._retryCache;
	      break;
	    default:
	      throw Error(formatProdErrorMessage(314));
	  }
	  null !== retryCache && retryCache.delete(wakeable);
	  retryTimedOutBoundary(boundaryFiber, retryLane);
	}
	function scheduleCallback$1(priorityLevel, callback) {
	  return scheduleCallback$3(priorityLevel, callback);
	}
	var firstScheduledRoot = null,
	  lastScheduledRoot = null,
	  didScheduleMicrotask = false,
	  mightHavePendingSyncWork = false,
	  isFlushingWork = false,
	  currentEventTransitionLane = 0;
	function ensureRootIsScheduled(root) {
	  root !== lastScheduledRoot &&
	    null === root.next &&
	    (null === lastScheduledRoot
	      ? (firstScheduledRoot = lastScheduledRoot = root)
	      : (lastScheduledRoot = lastScheduledRoot.next = root));
	  mightHavePendingSyncWork = true;
	  didScheduleMicrotask ||
	    ((didScheduleMicrotask = true), scheduleImmediateRootScheduleTask());
	}
	function flushSyncWorkAcrossRoots_impl(syncTransitionLanes, onlyLegacy) {
	  if (!isFlushingWork && mightHavePendingSyncWork) {
	    isFlushingWork = true;
	    do {
	      var didPerformSomeWork = false;
	      for (var root$190 = firstScheduledRoot; null !== root$190; ) {
	        if (0 !== syncTransitionLanes) {
	            var pendingLanes = root$190.pendingLanes;
	            if (0 === pendingLanes) var JSCompiler_inline_result = 0;
	            else {
	              var suspendedLanes = root$190.suspendedLanes,
	                pingedLanes = root$190.pingedLanes;
	              JSCompiler_inline_result =
	                (1 << (31 - clz32(42 | syncTransitionLanes) + 1)) - 1;
	              JSCompiler_inline_result &=
	                pendingLanes & ~(suspendedLanes & ~pingedLanes);
	              JSCompiler_inline_result =
	                JSCompiler_inline_result & 201326741
	                  ? (JSCompiler_inline_result & 201326741) | 1
	                  : JSCompiler_inline_result
	                    ? JSCompiler_inline_result | 2
	                    : 0;
	            }
	            0 !== JSCompiler_inline_result &&
	              ((didPerformSomeWork = true),
	              performSyncWorkOnRoot(root$190, JSCompiler_inline_result));
	          } else
	            (JSCompiler_inline_result = workInProgressRootRenderLanes),
	              (JSCompiler_inline_result = getNextLanes(
	                root$190,
	                root$190 === workInProgressRoot ? JSCompiler_inline_result : 0,
	                null !== root$190.cancelPendingCommit ||
	                  -1 !== root$190.timeoutHandle
	              )),
	              0 === (JSCompiler_inline_result & 3) ||
	                checkIfRootIsPrerendering(root$190, JSCompiler_inline_result) ||
	                ((didPerformSomeWork = true),
	                performSyncWorkOnRoot(root$190, JSCompiler_inline_result));
	        root$190 = root$190.next;
	      }
	    } while (didPerformSomeWork);
	    isFlushingWork = false;
	  }
	}
	function processRootScheduleInImmediateTask() {
	  processRootScheduleInMicrotask();
	}
	function processRootScheduleInMicrotask() {
	  mightHavePendingSyncWork = didScheduleMicrotask = false;
	  var syncTransitionLanes = 0;
	  0 !== currentEventTransitionLane &&
	    shouldAttemptEagerTransition() &&
	    (syncTransitionLanes = currentEventTransitionLane);
	  for (
	    var currentTime = now(), prev = null, root = firstScheduledRoot;
	    null !== root;

	  ) {
	    var next = root.next,
	      nextLanes = scheduleTaskForRootDuringMicrotask(root, currentTime);
	    if (0 === nextLanes)
	      (root.next = null),
	        null === prev ? (firstScheduledRoot = next) : (prev.next = next),
	        null === next && (lastScheduledRoot = prev);
	    else if (
	      ((prev = root), 0 !== syncTransitionLanes || 0 !== (nextLanes & 3))
	    )
	      mightHavePendingSyncWork = true;
	    root = next;
	  }
	  (0 !== pendingEffectsStatus && 5 !== pendingEffectsStatus) ||
	    flushSyncWorkAcrossRoots_impl(syncTransitionLanes);
	  0 !== currentEventTransitionLane && (currentEventTransitionLane = 0);
	}
	function scheduleTaskForRootDuringMicrotask(root, currentTime) {
	  for (
	    var suspendedLanes = root.suspendedLanes,
	      pingedLanes = root.pingedLanes,
	      expirationTimes = root.expirationTimes,
	      lanes = root.pendingLanes & -62914561;
	    0 < lanes;

	  ) {
	    var index$5 = 31 - clz32(lanes),
	      lane = 1 << index$5,
	      expirationTime = expirationTimes[index$5];
	    if (-1 === expirationTime) {
	      if (0 === (lane & suspendedLanes) || 0 !== (lane & pingedLanes))
	        expirationTimes[index$5] = computeExpirationTime(lane, currentTime);
	    } else expirationTime <= currentTime && (root.expiredLanes |= lane);
	    lanes &= ~lane;
	  }
	  currentTime = workInProgressRoot;
	  suspendedLanes = workInProgressRootRenderLanes;
	  suspendedLanes = getNextLanes(
	    root,
	    root === currentTime ? suspendedLanes : 0,
	    null !== root.cancelPendingCommit || -1 !== root.timeoutHandle
	  );
	  pingedLanes = root.callbackNode;
	  if (
	    0 === suspendedLanes ||
	    (root === currentTime &&
	      (2 === workInProgressSuspendedReason ||
	        9 === workInProgressSuspendedReason)) ||
	    null !== root.cancelPendingCommit
	  )
	    return (
	      null !== pingedLanes &&
	        null !== pingedLanes &&
	        cancelCallback$1(pingedLanes),
	      (root.callbackNode = null),
	      (root.callbackPriority = 0)
	    );
	  if (
	    0 === (suspendedLanes & 3) ||
	    checkIfRootIsPrerendering(root, suspendedLanes)
	  ) {
	    currentTime = suspendedLanes & -suspendedLanes;
	    if (currentTime === root.callbackPriority) return currentTime;
	    null !== pingedLanes && cancelCallback$1(pingedLanes);
	    switch (lanesToEventPriority(suspendedLanes)) {
	      case 2:
	      case 8:
	        suspendedLanes = UserBlockingPriority;
	        break;
	      case 32:
	        suspendedLanes = NormalPriority$1;
	        break;
	      case 268435456:
	        suspendedLanes = IdlePriority;
	        break;
	      default:
	        suspendedLanes = NormalPriority$1;
	    }
	    pingedLanes = performWorkOnRootViaSchedulerTask.bind(null, root);
	    suspendedLanes = scheduleCallback$3(suspendedLanes, pingedLanes);
	    root.callbackPriority = currentTime;
	    root.callbackNode = suspendedLanes;
	    return currentTime;
	  }
	  null !== pingedLanes && null !== pingedLanes && cancelCallback$1(pingedLanes);
	  root.callbackPriority = 2;
	  root.callbackNode = null;
	  return 2;
	}
	function performWorkOnRootViaSchedulerTask(root, didTimeout) {
	  if (0 !== pendingEffectsStatus && 5 !== pendingEffectsStatus)
	    return (root.callbackNode = null), (root.callbackPriority = 0), null;
	  var originalCallbackNode = root.callbackNode;
	  if (flushPendingEffects() && root.callbackNode !== originalCallbackNode)
	    return null;
	  var workInProgressRootRenderLanes$jscomp$0 = workInProgressRootRenderLanes;
	  workInProgressRootRenderLanes$jscomp$0 = getNextLanes(
	    root,
	    root === workInProgressRoot ? workInProgressRootRenderLanes$jscomp$0 : 0,
	    null !== root.cancelPendingCommit || -1 !== root.timeoutHandle
	  );
	  if (0 === workInProgressRootRenderLanes$jscomp$0) return null;
	  performWorkOnRoot(root, workInProgressRootRenderLanes$jscomp$0, didTimeout);
	  scheduleTaskForRootDuringMicrotask(root, now());
	  return null != root.callbackNode && root.callbackNode === originalCallbackNode
	    ? performWorkOnRootViaSchedulerTask.bind(null, root)
	    : null;
	}
	function performSyncWorkOnRoot(root, lanes) {
	  if (flushPendingEffects()) return null;
	  performWorkOnRoot(root, lanes, true);
	}
	function scheduleImmediateRootScheduleTask() {
	  scheduleMicrotask(function () {
	    0 !== (executionContext & 6)
	      ? scheduleCallback$3(
	          ImmediatePriority,
	          processRootScheduleInImmediateTask
	        )
	      : processRootScheduleInMicrotask();
	  });
	}
	function requestTransitionLane() {
	  if (0 === currentEventTransitionLane) {
	    var actionScopeLane = currentEntangledLane;
	    0 === actionScopeLane &&
	      ((actionScopeLane = nextTransitionUpdateLane),
	      (nextTransitionUpdateLane <<= 1),
	      0 === (nextTransitionUpdateLane & 261888) &&
	        (nextTransitionUpdateLane = 256));
	    currentEventTransitionLane = actionScopeLane;
	  }
	  return currentEventTransitionLane;
	}
	function coerceFormActionProp(actionProp) {
	  return null == actionProp ||
	    "symbol" === typeof actionProp ||
	    "boolean" === typeof actionProp
	    ? null
	    : "function" === typeof actionProp
	      ? actionProp
	      : sanitizeURL(actionProp);
	}
	function extractEvents$1(
	  dispatchQueue,
	  domEventName,
	  maybeTargetInst,
	  nativeEvent,
	  nativeEventTarget
	) {
	  if (
	    "submit" === domEventName &&
	    maybeTargetInst &&
	    maybeTargetInst.stateNode === nativeEventTarget
	  ) {
	    var action = coerceFormActionProp(
	        (nativeEventTarget[internalPropsKey] || null).action
	      ),
	      submitter = nativeEvent.submitter;
	    submitter &&
	      ((domEventName = (domEventName = submitter[internalPropsKey] || null)
	        ? coerceFormActionProp(domEventName.formAction)
	        : submitter.getAttribute("formAction")),
	      null !== domEventName && ((action = domEventName), (submitter = null)));
	    var event = new SyntheticEvent(
	      "action",
	      "action",
	      null,
	      nativeEvent,
	      nativeEventTarget
	    );
	    dispatchQueue.push({
	      event: event,
	      listeners: [
	        {
	          instance: null,
	          listener: function () {
	            if (nativeEvent.defaultPrevented) {
	              if (0 !== currentEventTransitionLane) {
	                var formData = new FormData(nativeEventTarget, submitter);
	                startHostTransition(
	                  maybeTargetInst,
	                  {
	                    pending: true,
	                    data: formData,
	                    method: nativeEventTarget.method,
	                    action: action
	                  },
	                  null,
	                  formData
	                );
	              }
	            } else
	              "function" === typeof action &&
	                (event.preventDefault(),
	                (formData = new FormData(nativeEventTarget, submitter)),
	                startHostTransition(
	                  maybeTargetInst,
	                  {
	                    pending: true,
	                    data: formData,
	                    method: nativeEventTarget.method,
	                    action: action
	                  },
	                  action,
	                  formData
	                ));
	          },
	          currentTarget: nativeEventTarget
	        }
	      ]
	    });
	  }
	}
	for (
	  var i$jscomp$inline_1667 = 0;
	  i$jscomp$inline_1667 < simpleEventPluginEvents.length;
	  i$jscomp$inline_1667++
	) {
	  var eventName$jscomp$inline_1668 =
	      simpleEventPluginEvents[i$jscomp$inline_1667],
	    domEventName$jscomp$inline_1669 =
	      eventName$jscomp$inline_1668.toLowerCase(),
	    capitalizedEvent$jscomp$inline_1670 =
	      eventName$jscomp$inline_1668[0].toUpperCase() +
	      eventName$jscomp$inline_1668.slice(1);
	  registerSimpleEvent(
	    domEventName$jscomp$inline_1669,
	    "on" + capitalizedEvent$jscomp$inline_1670
	  );
	}
	registerSimpleEvent(ANIMATION_END, "onAnimationEnd");
	registerSimpleEvent(ANIMATION_ITERATION, "onAnimationIteration");
	registerSimpleEvent(ANIMATION_START, "onAnimationStart");
	registerSimpleEvent("dblclick", "onDoubleClick");
	registerSimpleEvent("focusin", "onFocus");
	registerSimpleEvent("focusout", "onBlur");
	registerSimpleEvent(TRANSITION_RUN, "onTransitionRun");
	registerSimpleEvent(TRANSITION_START, "onTransitionStart");
	registerSimpleEvent(TRANSITION_CANCEL, "onTransitionCancel");
	registerSimpleEvent(TRANSITION_END, "onTransitionEnd");
	registerDirectEvent("onMouseEnter", ["mouseout", "mouseover"]);
	registerDirectEvent("onMouseLeave", ["mouseout", "mouseover"]);
	registerDirectEvent("onPointerEnter", ["pointerout", "pointerover"]);
	registerDirectEvent("onPointerLeave", ["pointerout", "pointerover"]);
	registerTwoPhaseEvent(
	  "onChange",
	  "change click focusin focusout input keydown keyup selectionchange".split(" ")
	);
	registerTwoPhaseEvent(
	  "onSelect",
	  "focusout contextmenu dragend focusin keydown keyup mousedown mouseup selectionchange".split(
	    " "
	  )
	);
	registerTwoPhaseEvent("onBeforeInput", [
	  "compositionend",
	  "keypress",
	  "textInput",
	  "paste"
	]);
	registerTwoPhaseEvent(
	  "onCompositionEnd",
	  "compositionend focusout keydown keypress keyup mousedown".split(" ")
	);
	registerTwoPhaseEvent(
	  "onCompositionStart",
	  "compositionstart focusout keydown keypress keyup mousedown".split(" ")
	);
	registerTwoPhaseEvent(
	  "onCompositionUpdate",
	  "compositionupdate focusout keydown keypress keyup mousedown".split(" ")
	);
	var mediaEventTypes =
	    "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(
	      " "
	    ),
	  nonDelegatedEvents = new Set(
	    "beforetoggle cancel close invalid load scroll scrollend toggle"
	      .split(" ")
	      .concat(mediaEventTypes)
	  );
	function processDispatchQueue(dispatchQueue, eventSystemFlags) {
	  eventSystemFlags = 0 !== (eventSystemFlags & 4);
	  for (var i = 0; i < dispatchQueue.length; i++) {
	    var _dispatchQueue$i = dispatchQueue[i],
	      event = _dispatchQueue$i.event;
	    _dispatchQueue$i = _dispatchQueue$i.listeners;
	    a: {
	      var previousInstance = void 0;
	      if (eventSystemFlags)
	        for (
	          var i$jscomp$0 = _dispatchQueue$i.length - 1;
	          0 <= i$jscomp$0;
	          i$jscomp$0--
	        ) {
	          var _dispatchListeners$i = _dispatchQueue$i[i$jscomp$0],
	            instance = _dispatchListeners$i.instance,
	            currentTarget = _dispatchListeners$i.currentTarget;
	          _dispatchListeners$i = _dispatchListeners$i.listener;
	          if (instance !== previousInstance && event.isPropagationStopped())
	            break a;
	          previousInstance = _dispatchListeners$i;
	          event.currentTarget = currentTarget;
	          try {
	            previousInstance(event);
	          } catch (error) {
	            reportGlobalError(error);
	          }
	          event.currentTarget = null;
	          previousInstance = instance;
	        }
	      else
	        for (
	          i$jscomp$0 = 0;
	          i$jscomp$0 < _dispatchQueue$i.length;
	          i$jscomp$0++
	        ) {
	          _dispatchListeners$i = _dispatchQueue$i[i$jscomp$0];
	          instance = _dispatchListeners$i.instance;
	          currentTarget = _dispatchListeners$i.currentTarget;
	          _dispatchListeners$i = _dispatchListeners$i.listener;
	          if (instance !== previousInstance && event.isPropagationStopped())
	            break a;
	          previousInstance = _dispatchListeners$i;
	          event.currentTarget = currentTarget;
	          try {
	            previousInstance(event);
	          } catch (error) {
	            reportGlobalError(error);
	          }
	          event.currentTarget = null;
	          previousInstance = instance;
	        }
	    }
	  }
	}
	function listenToNonDelegatedEvent(domEventName, targetElement) {
	  var JSCompiler_inline_result = targetElement[internalEventHandlersKey];
	  void 0 === JSCompiler_inline_result &&
	    (JSCompiler_inline_result = targetElement[internalEventHandlersKey] =
	      new Set());
	  var listenerSetKey = domEventName + "__bubble";
	  JSCompiler_inline_result.has(listenerSetKey) ||
	    (addTrappedEventListener(targetElement, domEventName, 2, false),
	    JSCompiler_inline_result.add(listenerSetKey));
	}
	function listenToNativeEvent(domEventName, isCapturePhaseListener, target) {
	  var eventSystemFlags = 0;
	  isCapturePhaseListener && (eventSystemFlags |= 4);
	  addTrappedEventListener(
	    target,
	    domEventName,
	    eventSystemFlags,
	    isCapturePhaseListener
	  );
	}
	var listeningMarker = "_reactListening" + Math.random().toString(36).slice(2);
	function listenToAllSupportedEvents(rootContainerElement) {
	  if (!rootContainerElement[listeningMarker]) {
	    rootContainerElement[listeningMarker] = true;
	    allNativeEvents.forEach(function (domEventName) {
	      "selectionchange" !== domEventName &&
	        (nonDelegatedEvents.has(domEventName) ||
	          listenToNativeEvent(domEventName, false, rootContainerElement),
	        listenToNativeEvent(domEventName, true, rootContainerElement));
	    });
	    var ownerDocument =
	      9 === rootContainerElement.nodeType
	        ? rootContainerElement
	        : rootContainerElement.ownerDocument;
	    null === ownerDocument ||
	      ownerDocument[listeningMarker] ||
	      ((ownerDocument[listeningMarker] = true),
	      listenToNativeEvent("selectionchange", false, ownerDocument));
	  }
	}
	function addTrappedEventListener(
	  targetContainer,
	  domEventName,
	  eventSystemFlags,
	  isCapturePhaseListener
	) {
	  switch (getEventPriority(domEventName)) {
	    case 2:
	      var listenerWrapper = dispatchDiscreteEvent;
	      break;
	    case 8:
	      listenerWrapper = dispatchContinuousEvent;
	      break;
	    default:
	      listenerWrapper = dispatchEvent;
	  }
	  eventSystemFlags = listenerWrapper.bind(
	    null,
	    domEventName,
	    eventSystemFlags,
	    targetContainer
	  );
	  listenerWrapper = void 0;
	  !passiveBrowserEventsSupported ||
	    ("touchstart" !== domEventName &&
	      "touchmove" !== domEventName &&
	      "wheel" !== domEventName) ||
	    (listenerWrapper = true);
	  isCapturePhaseListener
	    ? void 0 !== listenerWrapper
	      ? targetContainer.addEventListener(domEventName, eventSystemFlags, {
	          capture: true,
	          passive: listenerWrapper
	        })
	      : targetContainer.addEventListener(domEventName, eventSystemFlags, true)
	    : void 0 !== listenerWrapper
	      ? targetContainer.addEventListener(domEventName, eventSystemFlags, {
	          passive: listenerWrapper
	        })
	      : targetContainer.addEventListener(domEventName, eventSystemFlags, false);
	}
	function dispatchEventForPluginEventSystem(
	  domEventName,
	  eventSystemFlags,
	  nativeEvent,
	  targetInst$jscomp$0,
	  targetContainer
	) {
	  var ancestorInst = targetInst$jscomp$0;
	  if (
	    0 === (eventSystemFlags & 1) &&
	    0 === (eventSystemFlags & 2) &&
	    null !== targetInst$jscomp$0
	  )
	    a: for (;;) {
	      if (null === targetInst$jscomp$0) return;
	      var nodeTag = targetInst$jscomp$0.tag;
	      if (3 === nodeTag || 4 === nodeTag) {
	        var container = targetInst$jscomp$0.stateNode.containerInfo;
	        if (container === targetContainer) break;
	        if (4 === nodeTag)
	          for (nodeTag = targetInst$jscomp$0.return; null !== nodeTag; ) {
	            var grandTag = nodeTag.tag;
	            if (
	              (3 === grandTag || 4 === grandTag) &&
	              nodeTag.stateNode.containerInfo === targetContainer
	            )
	              return;
	            nodeTag = nodeTag.return;
	          }
	        for (; null !== container; ) {
	          nodeTag = getClosestInstanceFromNode(container);
	          if (null === nodeTag) return;
	          grandTag = nodeTag.tag;
	          if (
	            5 === grandTag ||
	            6 === grandTag ||
	            26 === grandTag ||
	            27 === grandTag
	          ) {
	            targetInst$jscomp$0 = ancestorInst = nodeTag;
	            continue a;
	          }
	          container = container.parentNode;
	        }
	      }
	      targetInst$jscomp$0 = targetInst$jscomp$0.return;
	    }
	  batchedUpdates$1(function () {
	    var targetInst = ancestorInst,
	      nativeEventTarget = getEventTarget(nativeEvent),
	      dispatchQueue = [];
	    a: {
	      var reactName = topLevelEventsToReactNames.get(domEventName);
	      if (void 0 !== reactName) {
	        var SyntheticEventCtor = SyntheticEvent,
	          reactEventType = domEventName;
	        switch (domEventName) {
	          case "keypress":
	            if (0 === getEventCharCode(nativeEvent)) break a;
	          case "keydown":
	          case "keyup":
	            SyntheticEventCtor = SyntheticKeyboardEvent;
	            break;
	          case "focusin":
	            reactEventType = "focus";
	            SyntheticEventCtor = SyntheticFocusEvent;
	            break;
	          case "focusout":
	            reactEventType = "blur";
	            SyntheticEventCtor = SyntheticFocusEvent;
	            break;
	          case "beforeblur":
	          case "afterblur":
	            SyntheticEventCtor = SyntheticFocusEvent;
	            break;
	          case "click":
	            if (2 === nativeEvent.button) break a;
	          case "auxclick":
	          case "dblclick":
	          case "mousedown":
	          case "mousemove":
	          case "mouseup":
	          case "mouseout":
	          case "mouseover":
	          case "contextmenu":
	            SyntheticEventCtor = SyntheticMouseEvent;
	            break;
	          case "drag":
	          case "dragend":
	          case "dragenter":
	          case "dragexit":
	          case "dragleave":
	          case "dragover":
	          case "dragstart":
	          case "drop":
	            SyntheticEventCtor = SyntheticDragEvent;
	            break;
	          case "touchcancel":
	          case "touchend":
	          case "touchmove":
	          case "touchstart":
	            SyntheticEventCtor = SyntheticTouchEvent;
	            break;
	          case ANIMATION_END:
	          case ANIMATION_ITERATION:
	          case ANIMATION_START:
	            SyntheticEventCtor = SyntheticAnimationEvent;
	            break;
	          case TRANSITION_END:
	            SyntheticEventCtor = SyntheticTransitionEvent;
	            break;
	          case "scroll":
	          case "scrollend":
	            SyntheticEventCtor = SyntheticUIEvent;
	            break;
	          case "wheel":
	            SyntheticEventCtor = SyntheticWheelEvent;
	            break;
	          case "copy":
	          case "cut":
	          case "paste":
	            SyntheticEventCtor = SyntheticClipboardEvent;
	            break;
	          case "gotpointercapture":
	          case "lostpointercapture":
	          case "pointercancel":
	          case "pointerdown":
	          case "pointermove":
	          case "pointerout":
	          case "pointerover":
	          case "pointerup":
	            SyntheticEventCtor = SyntheticPointerEvent;
	            break;
	          case "submit":
	            SyntheticEventCtor = SyntheticSubmitEvent;
	            break;
	          case "toggle":
	          case "beforetoggle":
	            SyntheticEventCtor = SyntheticToggleEvent;
	        }
	        var inCapturePhase = 0 !== (eventSystemFlags & 4),
	          accumulateTargetOnly =
	            !inCapturePhase &&
	            ("scroll" === domEventName || "scrollend" === domEventName),
	          reactEventName = inCapturePhase
	            ? null !== reactName
	              ? reactName + "Capture"
	              : null
	            : reactName;
	        inCapturePhase = [];
	        for (
	          var instance = targetInst, lastHostComponent;
	          null !== instance;

	        ) {
	          var _instance = instance;
	          lastHostComponent = _instance.stateNode;
	          _instance = _instance.tag;
	          (5 !== _instance && 26 !== _instance && 27 !== _instance) ||
	            null === lastHostComponent ||
	            null === reactEventName ||
	            ((_instance = getListener(instance, reactEventName)),
	            null != _instance &&
	              inCapturePhase.push(
	                createDispatchListener(instance, _instance, lastHostComponent)
	              ));
	          if (accumulateTargetOnly) break;
	          instance = instance.return;
	        }
	        0 < inCapturePhase.length &&
	          ((reactName = new SyntheticEventCtor(
	            reactName,
	            reactEventType,
	            null,
	            nativeEvent,
	            nativeEventTarget
	          )),
	          dispatchQueue.push({ event: reactName, listeners: inCapturePhase }));
	      }
	    }
	    if (0 === (eventSystemFlags & 7)) {
	      a: {
	        SyntheticEventCtor =
	          "mouseover" === domEventName || "pointerover" === domEventName;
	        reactName =
	          "mouseout" === domEventName || "pointerout" === domEventName;
	        if (
	          SyntheticEventCtor &&
	          nativeEvent !== currentReplayingEvent &&
	          (reactEventType =
	            nativeEvent.relatedTarget || nativeEvent.fromElement) &&
	          (getClosestInstanceFromNode(reactEventType) ||
	            reactEventType[internalContainerInstanceKey])
	        )
	          break a;
	        if (reactName || SyntheticEventCtor) {
	          reactEventType =
	            nativeEventTarget.window === nativeEventTarget
	              ? nativeEventTarget
	              : (SyntheticEventCtor = nativeEventTarget.ownerDocument)
	                ? SyntheticEventCtor.defaultView ||
	                  SyntheticEventCtor.parentWindow
	                : window;
	          if (reactName) {
	            if (
	              ((SyntheticEventCtor =
	                nativeEvent.relatedTarget || nativeEvent.toElement),
	              (reactName = targetInst),
	              (SyntheticEventCtor = SyntheticEventCtor
	                ? getClosestInstanceFromNode(SyntheticEventCtor)
	                : null),
	              null !== SyntheticEventCtor &&
	                ((accumulateTargetOnly =
	                  getNearestMountedFiber(SyntheticEventCtor)),
	                (inCapturePhase = SyntheticEventCtor.tag),
	                SyntheticEventCtor !== accumulateTargetOnly ||
	                  (5 !== inCapturePhase &&
	                    27 !== inCapturePhase &&
	                    6 !== inCapturePhase)))
	            )
	              SyntheticEventCtor = null;
	          } else (reactName = null), (SyntheticEventCtor = targetInst);
	          if (reactName !== SyntheticEventCtor) {
	            inCapturePhase = SyntheticMouseEvent;
	            _instance = "onMouseLeave";
	            reactEventName = "onMouseEnter";
	            instance = "mouse";
	            if ("pointerout" === domEventName || "pointerover" === domEventName)
	              (inCapturePhase = SyntheticPointerEvent),
	                (_instance = "onPointerLeave"),
	                (reactEventName = "onPointerEnter"),
	                (instance = "pointer");
	            accumulateTargetOnly =
	              null == reactName
	                ? reactEventType
	                : getNodeFromInstance(reactName);
	            lastHostComponent =
	              null == SyntheticEventCtor
	                ? reactEventType
	                : getNodeFromInstance(SyntheticEventCtor);
	            reactEventType = new inCapturePhase(
	              _instance,
	              instance + "leave",
	              reactName,
	              nativeEvent,
	              nativeEventTarget
	            );
	            reactEventType.target = accumulateTargetOnly;
	            reactEventType.relatedTarget = lastHostComponent;
	            _instance = null;
	            getClosestInstanceFromNode(nativeEventTarget) === targetInst &&
	              ((inCapturePhase = new inCapturePhase(
	                reactEventName,
	                instance + "enter",
	                SyntheticEventCtor,
	                nativeEvent,
	                nativeEventTarget
	              )),
	              (inCapturePhase.target = lastHostComponent),
	              (inCapturePhase.relatedTarget = accumulateTargetOnly),
	              (_instance = inCapturePhase));
	            accumulateTargetOnly = _instance;
	            inCapturePhase =
	              reactName && SyntheticEventCtor
	                ? getLowestCommonAncestor(
	                    reactName,
	                    SyntheticEventCtor,
	                    getParent
	                  )
	                : null;
	            null !== reactName &&
	              accumulateEnterLeaveListenersForEvent(
	                dispatchQueue,
	                reactEventType,
	                reactName,
	                inCapturePhase,
	                !1
	              );
	            null !== SyntheticEventCtor &&
	              null !== accumulateTargetOnly &&
	              accumulateEnterLeaveListenersForEvent(
	                dispatchQueue,
	                accumulateTargetOnly,
	                SyntheticEventCtor,
	                inCapturePhase,
	                !0
	              );
	          }
	        }
	      }
	      a: {
	        reactName = targetInst ? getNodeFromInstance(targetInst) : window;
	        SyntheticEventCtor =
	          reactName.nodeName && reactName.nodeName.toLowerCase();
	        if (
	          "select" === SyntheticEventCtor ||
	          ("input" === SyntheticEventCtor && "file" === reactName.type)
	        )
	          var getTargetInstFunc = getTargetInstForChangeEvent;
	        else if (isTextInputElement(reactName))
	          if (isInputEventSupported)
	            getTargetInstFunc = getTargetInstForInputOrChangeEvent;
	          else {
	            getTargetInstFunc = getTargetInstForInputEventPolyfill;
	            var handleEventFunc = handleEventsForInputEventPolyfill;
	          }
	        else
	          (SyntheticEventCtor = reactName.nodeName),
	            !SyntheticEventCtor ||
	            "input" !== SyntheticEventCtor.toLowerCase() ||
	            ("checkbox" !== reactName.type && "radio" !== reactName.type)
	              ? targetInst &&
	                isCustomElement(targetInst.elementType) &&
	                (getTargetInstFunc = getTargetInstForChangeEvent)
	              : (getTargetInstFunc = getTargetInstForClickEvent);
	        if (
	          getTargetInstFunc &&
	          (getTargetInstFunc = getTargetInstFunc(domEventName, targetInst))
	        ) {
	          createAndAccumulateChangeEvent(
	            dispatchQueue,
	            getTargetInstFunc,
	            nativeEvent,
	            nativeEventTarget
	          );
	          break a;
	        }
	        handleEventFunc && handleEventFunc(domEventName, reactName, targetInst);
	      }
	      handleEventFunc = targetInst ? getNodeFromInstance(targetInst) : window;
	      switch (domEventName) {
	        case "focusin":
	          if (
	            isTextInputElement(handleEventFunc) ||
	            "true" === handleEventFunc.contentEditable
	          )
	            (activeElement = handleEventFunc),
	              (activeElementInst = targetInst),
	              (lastSelection = null);
	          break;
	        case "focusout":
	          lastSelection = activeElementInst = activeElement = null;
	          break;
	        case "mousedown":
	          mouseDown = !0;
	          break;
	        case "contextmenu":
	        case "mouseup":
	        case "dragend":
	          mouseDown = !1;
	          constructSelectEvent(dispatchQueue, nativeEvent, nativeEventTarget);
	          break;
	        case "selectionchange":
	          if (skipSelectionChangeEvent) break;
	        case "keydown":
	        case "keyup":
	          constructSelectEvent(dispatchQueue, nativeEvent, nativeEventTarget);
	      }
	      var fallbackData;
	      if (canUseCompositionEvent)
	        b: {
	          switch (domEventName) {
	            case "compositionstart":
	              var eventType = "onCompositionStart";
	              break b;
	            case "compositionend":
	              eventType = "onCompositionEnd";
	              break b;
	            case "compositionupdate":
	              eventType = "onCompositionUpdate";
	              break b;
	          }
	          eventType = void 0;
	        }
	      else
	        isComposing
	          ? isFallbackCompositionEnd(domEventName, nativeEvent) &&
	            (eventType = "onCompositionEnd")
	          : "keydown" === domEventName &&
	            229 === nativeEvent.keyCode &&
	            (eventType = "onCompositionStart");
	      eventType &&
	        (useFallbackCompositionData &&
	          "ko" !== nativeEvent.locale &&
	          (isComposing || "onCompositionStart" !== eventType
	            ? "onCompositionEnd" === eventType &&
	              isComposing &&
	              (fallbackData = getData())
	            : ((root = nativeEventTarget),
	              (startText = "value" in root ? root.value : root.textContent),
	              (isComposing = !0))),
	        (handleEventFunc = accumulateTwoPhaseListeners(targetInst, eventType)),
	        0 < handleEventFunc.length &&
	          ((eventType = new SyntheticCompositionEvent(
	            eventType,
	            domEventName,
	            null,
	            nativeEvent,
	            nativeEventTarget
	          )),
	          dispatchQueue.push({ event: eventType, listeners: handleEventFunc }),
	          fallbackData
	            ? (eventType.data = fallbackData)
	            : ((fallbackData = getDataFromCustomEvent(nativeEvent)),
	              null !== fallbackData && (eventType.data = fallbackData))));
	      if (
	        (fallbackData = canUseTextInputEvent
	          ? getNativeBeforeInputChars(domEventName, nativeEvent)
	          : getFallbackBeforeInputChars(domEventName, nativeEvent))
	      )
	        (eventType = accumulateTwoPhaseListeners(targetInst, "onBeforeInput")),
	          0 < eventType.length &&
	            ((handleEventFunc = new SyntheticCompositionEvent(
	              "onBeforeInput",
	              "beforeinput",
	              null,
	              nativeEvent,
	              nativeEventTarget
	            )),
	            dispatchQueue.push({
	              event: handleEventFunc,
	              listeners: eventType
	            }),
	            (handleEventFunc.data = fallbackData));
	      extractEvents$1(
	        dispatchQueue,
	        domEventName,
	        targetInst,
	        nativeEvent,
	        nativeEventTarget
	      );
	    }
	    processDispatchQueue(dispatchQueue, eventSystemFlags);
	  });
	}
	function createDispatchListener(instance, listener, currentTarget) {
	  return {
	    instance: instance,
	    listener: listener,
	    currentTarget: currentTarget
	  };
	}
	function accumulateTwoPhaseListeners(targetFiber, reactName) {
	  for (
	    var captureName = reactName + "Capture", listeners = [];
	    null !== targetFiber;

	  ) {
	    var _instance2 = targetFiber,
	      stateNode = _instance2.stateNode;
	    _instance2 = _instance2.tag;
	    (5 !== _instance2 && 26 !== _instance2 && 27 !== _instance2) ||
	      null === stateNode ||
	      ((_instance2 = getListener(targetFiber, captureName)),
	      null != _instance2 &&
	        listeners.unshift(
	          createDispatchListener(targetFiber, _instance2, stateNode)
	        ),
	      (_instance2 = getListener(targetFiber, reactName)),
	      null != _instance2 &&
	        listeners.push(
	          createDispatchListener(targetFiber, _instance2, stateNode)
	        ));
	    if (3 === targetFiber.tag) return listeners;
	    targetFiber = targetFiber.return;
	  }
	  return [];
	}
	function getParent(inst) {
	  if (null === inst) return null;
	  do inst = inst.return;
	  while (inst && 5 !== inst.tag && 27 !== inst.tag);
	  return inst ? inst : null;
	}
	function accumulateEnterLeaveListenersForEvent(
	  dispatchQueue,
	  event,
	  target,
	  common,
	  inCapturePhase
	) {
	  for (
	    var registrationName = event._reactName, listeners = [];
	    null !== target && target !== common;

	  ) {
	    var _instance3 = target,
	      alternate = _instance3.alternate,
	      stateNode = _instance3.stateNode;
	    _instance3 = _instance3.tag;
	    if (null !== alternate && alternate === common) break;
	    (5 !== _instance3 && 26 !== _instance3 && 27 !== _instance3) ||
	      null === stateNode ||
	      ((alternate = stateNode),
	      inCapturePhase
	        ? ((stateNode = getListener(target, registrationName)),
	          null != stateNode &&
	            listeners.unshift(
	              createDispatchListener(target, stateNode, alternate)
	            ))
	        : inCapturePhase ||
	          ((stateNode = getListener(target, registrationName)),
	          null != stateNode &&
	            listeners.push(
	              createDispatchListener(target, stateNode, alternate)
	            )));
	    target = target.return;
	  }
	  0 !== listeners.length &&
	    dispatchQueue.push({ event: event, listeners: listeners });
	}
	var NORMALIZE_NEWLINES_REGEX = /\r\n?/g,
	  NORMALIZE_NULL_AND_REPLACEMENT_REGEX = /\u0000|\uFFFD/g;
	function normalizeMarkupForTextOrAttribute(markup) {
	  return ("string" === typeof markup ? markup : "" + markup)
	    .replace(NORMALIZE_NEWLINES_REGEX, "\n")
	    .replace(NORMALIZE_NULL_AND_REPLACEMENT_REGEX, "");
	}
	function checkForUnmatchedText(serverText, clientText) {
	  clientText = normalizeMarkupForTextOrAttribute(clientText);
	  return normalizeMarkupForTextOrAttribute(serverText) === clientText ? true : false;
	}
	function setProp(domElement, tag, key, value, props, prevValue) {
	  switch (key) {
	    case "children":
	      if ("string" === typeof value)
	        "body" === tag ||
	          ("textarea" === tag && "" === value) ||
	          setTextContent(domElement, value);
	      else if ("number" === typeof value || "bigint" === typeof value)
	        "body" !== tag && setTextContent(domElement, "" + value);
	      else return;
	      break;
	    case "className":
	      setValueForKnownAttribute(domElement, "class", value);
	      break;
	    case "tabIndex":
	      setValueForKnownAttribute(domElement, "tabindex", value);
	      break;
	    case "dir":
	    case "role":
	    case "viewBox":
	    case "width":
	    case "height":
	      setValueForKnownAttribute(domElement, key, value);
	      break;
	    case "style":
	      setValueForStyles(domElement, value, prevValue);
	      return;
	    case "data":
	      if ("object" !== tag) {
	        setValueForKnownAttribute(domElement, "data", value);
	        break;
	      }
	    case "src":
	    case "href":
	      if ("" === value && ("a" !== tag || "href" !== key)) {
	        domElement.removeAttribute(key);
	        break;
	      }
	      if (
	        null == value ||
	        "function" === typeof value ||
	        "symbol" === typeof value ||
	        "boolean" === typeof value
	      ) {
	        domElement.removeAttribute(key);
	        break;
	      }
	      value = sanitizeURL(value);
	      domElement.setAttribute(key, value);
	      break;
	    case "action":
	    case "formAction":
	      if ("function" === typeof value) {
	        domElement.setAttribute(
	          key,
	          "javascript:throw new Error('A React form was unexpectedly submitted. If you called form.submit() manually, consider using form.requestSubmit() instead. If you\\'re trying to use event.stopPropagation() in a submit event handler, consider also calling event.preventDefault().')"
	        );
	        break;
	      } else
	        "function" === typeof prevValue &&
	          ("formAction" === key
	            ? ("input" !== tag &&
	                setProp(domElement, tag, "name", props.name, props, null),
	              setProp(
	                domElement,
	                tag,
	                "formEncType",
	                props.formEncType,
	                props,
	                null
	              ),
	              setProp(
	                domElement,
	                tag,
	                "formMethod",
	                props.formMethod,
	                props,
	                null
	              ),
	              setProp(
	                domElement,
	                tag,
	                "formTarget",
	                props.formTarget,
	                props,
	                null
	              ))
	            : (setProp(domElement, tag, "encType", props.encType, props, null),
	              setProp(domElement, tag, "method", props.method, props, null),
	              setProp(domElement, tag, "target", props.target, props, null)));
	      if (
	        null == value ||
	        "symbol" === typeof value ||
	        "boolean" === typeof value
	      ) {
	        domElement.removeAttribute(key);
	        break;
	      }
	      value = sanitizeURL(value);
	      domElement.setAttribute(key, value);
	      break;
	    case "onClick":
	      null != value && (domElement.onclick = noop$1);
	      return;
	    case "onScroll":
	      null != value && listenToNonDelegatedEvent("scroll", domElement);
	      return;
	    case "onScrollEnd":
	      null != value && listenToNonDelegatedEvent("scrollend", domElement);
	      return;
	    case "dangerouslySetInnerHTML":
	      if (null != value) {
	        if ("object" !== typeof value || !("__html" in value))
	          throw Error(formatProdErrorMessage(61));
	        key = value.__html;
	        if (null != key) {
	          if (null != props.children) throw Error(formatProdErrorMessage(60));
	          (null != prevValue ? prevValue.__html : void 0) !== key &&
	            (domElement.innerHTML = key);
	        }
	      }
	      break;
	    case "multiple":
	      domElement.multiple =
	        value && "function" !== typeof value && "symbol" !== typeof value;
	      break;
	    case "muted":
	      domElement.muted =
	        value && "function" !== typeof value && "symbol" !== typeof value;
	      break;
	    case "suppressContentEditableWarning":
	    case "suppressHydrationWarning":
	    case "defaultValue":
	    case "defaultChecked":
	    case "innerHTML":
	    case "ref":
	      break;
	    case "autoFocus":
	      break;
	    case "xlinkHref":
	      if (
	        null == value ||
	        "function" === typeof value ||
	        "boolean" === typeof value ||
	        "symbol" === typeof value
	      ) {
	        domElement.removeAttribute("xlink:href");
	        break;
	      }
	      key = sanitizeURL(value);
	      domElement.setAttributeNS(
	        "http://www.w3.org/1999/xlink",
	        "xlink:href",
	        key
	      );
	      break;
	    case "contentEditable":
	    case "spellCheck":
	    case "draggable":
	    case "value":
	    case "autoReverse":
	    case "externalResourcesRequired":
	    case "focusable":
	    case "preserveAlpha":
	      null != value && "function" !== typeof value && "symbol" !== typeof value
	        ? domElement.setAttribute(key, value)
	        : domElement.removeAttribute(key);
	      break;
	    case "inert":
	    case "allowFullScreen":
	    case "async":
	    case "autoPlay":
	    case "controls":
	    case "credentialless":
	    case "default":
	    case "defer":
	    case "disabled":
	    case "disablePictureInPicture":
	    case "disableRemotePlayback":
	    case "formNoValidate":
	    case "hidden":
	    case "loop":
	    case "noModule":
	    case "noValidate":
	    case "open":
	    case "playsInline":
	    case "readOnly":
	    case "required":
	    case "reversed":
	    case "scoped":
	    case "seamless":
	    case "itemScope":
	      value && "function" !== typeof value && "symbol" !== typeof value
	        ? domElement.setAttribute(key, "")
	        : domElement.removeAttribute(key);
	      break;
	    case "capture":
	    case "download":
	      true === value
	        ? domElement.setAttribute(key, "")
	        : false !== value &&
	            null != value &&
	            "function" !== typeof value &&
	            "symbol" !== typeof value
	          ? domElement.setAttribute(key, value)
	          : domElement.removeAttribute(key);
	      break;
	    case "cols":
	    case "rows":
	    case "size":
	    case "span":
	      null != value &&
	      "function" !== typeof value &&
	      "symbol" !== typeof value &&
	      !isNaN(value) &&
	      1 <= value
	        ? domElement.setAttribute(key, value)
	        : domElement.removeAttribute(key);
	      break;
	    case "rowSpan":
	    case "start":
	      null == value ||
	      "function" === typeof value ||
	      "symbol" === typeof value ||
	      isNaN(value)
	        ? domElement.removeAttribute(key)
	        : domElement.setAttribute(key, value);
	      break;
	    case "popover":
	      listenToNonDelegatedEvent("beforetoggle", domElement);
	      listenToNonDelegatedEvent("toggle", domElement);
	      setValueForAttribute(domElement, "popover", value);
	      break;
	    case "xlinkActuate":
	      setValueForNamespacedAttribute(
	        domElement,
	        "http://www.w3.org/1999/xlink",
	        "xlink:actuate",
	        value
	      );
	      break;
	    case "xlinkArcrole":
	      setValueForNamespacedAttribute(
	        domElement,
	        "http://www.w3.org/1999/xlink",
	        "xlink:arcrole",
	        value
	      );
	      break;
	    case "xlinkRole":
	      setValueForNamespacedAttribute(
	        domElement,
	        "http://www.w3.org/1999/xlink",
	        "xlink:role",
	        value
	      );
	      break;
	    case "xlinkShow":
	      setValueForNamespacedAttribute(
	        domElement,
	        "http://www.w3.org/1999/xlink",
	        "xlink:show",
	        value
	      );
	      break;
	    case "xlinkTitle":
	      setValueForNamespacedAttribute(
	        domElement,
	        "http://www.w3.org/1999/xlink",
	        "xlink:title",
	        value
	      );
	      break;
	    case "xlinkType":
	      setValueForNamespacedAttribute(
	        domElement,
	        "http://www.w3.org/1999/xlink",
	        "xlink:type",
	        value
	      );
	      break;
	    case "xmlBase":
	      setValueForNamespacedAttribute(
	        domElement,
	        "http://www.w3.org/XML/1998/namespace",
	        "xml:base",
	        value
	      );
	      break;
	    case "xmlLang":
	      setValueForNamespacedAttribute(
	        domElement,
	        "http://www.w3.org/XML/1998/namespace",
	        "xml:lang",
	        value
	      );
	      break;
	    case "xmlSpace":
	      setValueForNamespacedAttribute(
	        domElement,
	        "http://www.w3.org/XML/1998/namespace",
	        "xml:space",
	        value
	      );
	      break;
	    case "is":
	      setValueForAttribute(domElement, "is", value);
	      break;
	    case "innerText":
	    case "textContent":
	      return;
	    default:
	      if (
	        !(2 < key.length) ||
	        ("o" !== key[0] && "O" !== key[0]) ||
	        ("n" !== key[1] && "N" !== key[1])
	      )
	        (key = aliases.get(key) || key),
	          setValueForAttribute(domElement, key, value);
	      else return;
	  }
	  viewTransitionMutationContext = true;
	}
	function setPropOnCustomElement(domElement, tag, key, value, props, prevValue) {
	  switch (key) {
	    case "style":
	      setValueForStyles(domElement, value, prevValue);
	      return;
	    case "dangerouslySetInnerHTML":
	      if (null != value) {
	        if ("object" !== typeof value || !("__html" in value))
	          throw Error(formatProdErrorMessage(61));
	        key = value.__html;
	        if (null != key) {
	          if (null != props.children) throw Error(formatProdErrorMessage(60));
	          (null != prevValue ? prevValue.__html : void 0) !== key &&
	            (domElement.innerHTML = key);
	        }
	      }
	      break;
	    case "children":
	      if ("string" === typeof value) setTextContent(domElement, value);
	      else if ("number" === typeof value || "bigint" === typeof value)
	        setTextContent(domElement, "" + value);
	      else return;
	      break;
	    case "onScroll":
	      null != value && listenToNonDelegatedEvent("scroll", domElement);
	      return;
	    case "onScrollEnd":
	      null != value && listenToNonDelegatedEvent("scrollend", domElement);
	      return;
	    case "onClick":
	      null != value && (domElement.onclick = noop$1);
	      return;
	    case "suppressContentEditableWarning":
	    case "suppressHydrationWarning":
	    case "innerHTML":
	    case "ref":
	      return;
	    case "innerText":
	    case "textContent":
	      return;
	    default:
	      if (!registrationNameDependencies.hasOwnProperty(key))
	        a: {
	          if (
	            "o" === key[0] &&
	            "n" === key[1] &&
	            ((props = key.endsWith("Capture")),
	            (prevValue = key.slice(2, props ? key.length - 7 : void 0)),
	            (tag = domElement[internalPropsKey] || null),
	            (tag = null != tag ? tag[key] : null),
	            "function" === typeof tag &&
	              domElement.removeEventListener(prevValue, tag, props),
	            "function" === typeof value)
	          ) {
	            "function" !== typeof tag &&
	              null !== tag &&
	              (key in domElement
	                ? (domElement[key] = null)
	                : domElement.hasAttribute(key) &&
	                  domElement.removeAttribute(key));
	            domElement.addEventListener(prevValue, value, props);
	            break a;
	          }
	          viewTransitionMutationContext = true;
	          key in domElement
	            ? (domElement[key] = value)
	            : true === value
	              ? domElement.setAttribute(key, "")
	              : setValueForAttribute(domElement, key, value);
	        }
	      return;
	  }
	  viewTransitionMutationContext = true;
	}
	function setInitialProperties(domElement, tag, props) {
	  switch (tag) {
	    case "div":
	    case "span":
	    case "svg":
	    case "path":
	    case "a":
	    case "g":
	    case "p":
	    case "li":
	      break;
	    case "img":
	      listenToNonDelegatedEvent("error", domElement);
	      listenToNonDelegatedEvent("load", domElement);
	      var hasSrc = false,
	        hasSrcSet = false,
	        propKey;
	      for (propKey in props)
	        if (props.hasOwnProperty(propKey)) {
	          var propValue = props[propKey];
	          if (null != propValue)
	            switch (propKey) {
	              case "src":
	                hasSrc = true;
	                break;
	              case "srcSet":
	                hasSrcSet = true;
	                break;
	              case "children":
	              case "dangerouslySetInnerHTML":
	                throw Error(formatProdErrorMessage(137, tag));
	              default:
	                setProp(domElement, tag, propKey, propValue, props, null);
	            }
	        }
	      hasSrcSet &&
	        setProp(domElement, tag, "srcSet", props.srcSet, props, null);
	      hasSrc && setProp(domElement, tag, "src", props.src, props, null);
	      return;
	    case "input":
	      listenToNonDelegatedEvent("invalid", domElement);
	      var defaultValue = (propKey = propValue = hasSrcSet = null),
	        checked = null,
	        defaultChecked = null;
	      for (hasSrc in props)
	        if (props.hasOwnProperty(hasSrc)) {
	          var propValue$204 = props[hasSrc];
	          if (null != propValue$204)
	            switch (hasSrc) {
	              case "name":
	                hasSrcSet = propValue$204;
	                break;
	              case "type":
	                propValue = propValue$204;
	                break;
	              case "checked":
	                checked = propValue$204;
	                break;
	              case "defaultChecked":
	                defaultChecked = propValue$204;
	                break;
	              case "value":
	                propKey = propValue$204;
	                break;
	              case "defaultValue":
	                defaultValue = propValue$204;
	                break;
	              case "children":
	              case "dangerouslySetInnerHTML":
	                if (null != propValue$204)
	                  throw Error(formatProdErrorMessage(137, tag));
	                break;
	              default:
	                setProp(domElement, tag, hasSrc, propValue$204, props, null);
	            }
	        }
	      initInput(
	        domElement,
	        propKey,
	        defaultValue,
	        checked,
	        defaultChecked,
	        propValue,
	        hasSrcSet,
	        false
	      );
	      return;
	    case "select":
	      listenToNonDelegatedEvent("invalid", domElement);
	      hasSrc = propValue = propKey = null;
	      for (hasSrcSet in props)
	        if (
	          props.hasOwnProperty(hasSrcSet) &&
	          ((defaultValue = props[hasSrcSet]), null != defaultValue)
	        )
	          switch (hasSrcSet) {
	            case "value":
	              propKey = defaultValue;
	              break;
	            case "defaultValue":
	              propValue = defaultValue;
	              break;
	            case "multiple":
	              hasSrc = defaultValue;
	            default:
	              setProp(domElement, tag, hasSrcSet, defaultValue, props, null);
	          }
	      tag = propKey;
	      props = propValue;
	      domElement.multiple = !!hasSrc;
	      null != tag
	        ? updateOptions(domElement, !!hasSrc, tag, false)
	        : null != props && updateOptions(domElement, !!hasSrc, props, true);
	      return;
	    case "textarea":
	      listenToNonDelegatedEvent("invalid", domElement);
	      propKey = hasSrcSet = hasSrc = null;
	      for (propValue in props)
	        if (
	          props.hasOwnProperty(propValue) &&
	          ((defaultValue = props[propValue]), null != defaultValue)
	        )
	          switch (propValue) {
	            case "value":
	              hasSrc = defaultValue;
	              break;
	            case "defaultValue":
	              hasSrcSet = defaultValue;
	              break;
	            case "children":
	              propKey = defaultValue;
	              break;
	            case "dangerouslySetInnerHTML":
	              if (null != defaultValue) throw Error(formatProdErrorMessage(91));
	              break;
	            default:
	              setProp(domElement, tag, propValue, defaultValue, props, null);
	          }
	      initTextarea(domElement, hasSrc, hasSrcSet, propKey);
	      return;
	    case "option":
	      for (checked in props)
	        if (
	          props.hasOwnProperty(checked) &&
	          ((hasSrc = props[checked]), null != hasSrc)
	        )
	          switch (checked) {
	            case "selected":
	              domElement.selected =
	                hasSrc &&
	                "function" !== typeof hasSrc &&
	                "symbol" !== typeof hasSrc;
	              break;
	            default:
	              setProp(domElement, tag, checked, hasSrc, props, null);
	          }
	      return;
	    case "dialog":
	      listenToNonDelegatedEvent("beforetoggle", domElement);
	      listenToNonDelegatedEvent("toggle", domElement);
	      listenToNonDelegatedEvent("cancel", domElement);
	      listenToNonDelegatedEvent("close", domElement);
	      break;
	    case "iframe":
	    case "object":
	      listenToNonDelegatedEvent("load", domElement);
	      break;
	    case "video":
	    case "audio":
	      for (hasSrc = 0; hasSrc < mediaEventTypes.length; hasSrc++)
	        listenToNonDelegatedEvent(mediaEventTypes[hasSrc], domElement);
	      break;
	    case "image":
	      listenToNonDelegatedEvent("error", domElement);
	      listenToNonDelegatedEvent("load", domElement);
	      break;
	    case "details":
	      listenToNonDelegatedEvent("toggle", domElement);
	      break;
	    case "embed":
	    case "source":
	    case "link":
	      listenToNonDelegatedEvent("error", domElement),
	        listenToNonDelegatedEvent("load", domElement);
	    case "area":
	    case "base":
	    case "br":
	    case "col":
	    case "hr":
	    case "keygen":
	    case "meta":
	    case "param":
	    case "track":
	    case "wbr":
	    case "menuitem":
	      for (defaultChecked in props)
	        if (
	          props.hasOwnProperty(defaultChecked) &&
	          ((hasSrc = props[defaultChecked]), null != hasSrc)
	        )
	          switch (defaultChecked) {
	            case "children":
	            case "dangerouslySetInnerHTML":
	              throw Error(formatProdErrorMessage(137, tag));
	            default:
	              setProp(domElement, tag, defaultChecked, hasSrc, props, null);
	          }
	      return;
	    default:
	      if (isCustomElement(tag)) {
	        for (propValue$204 in props)
	          props.hasOwnProperty(propValue$204) &&
	            ((hasSrc = props[propValue$204]),
	            void 0 !== hasSrc &&
	              setPropOnCustomElement(
	                domElement,
	                tag,
	                propValue$204,
	                hasSrc,
	                props,
	                void 0
	              ));
	        return;
	      }
	  }
	  for (defaultValue in props)
	    props.hasOwnProperty(defaultValue) &&
	      ((hasSrc = props[defaultValue]),
	      null != hasSrc &&
	        setProp(domElement, tag, defaultValue, hasSrc, props, null));
	}
	var emptyProps = {};
	function updateProperties(domElement, tag, lastProps, nextProps) {
	  switch (tag) {
	    case "div":
	    case "span":
	    case "svg":
	    case "path":
	    case "a":
	    case "g":
	    case "p":
	    case "li":
	      break;
	    case "input":
	      var name = null,
	        type = null,
	        value = null,
	        defaultValue = null,
	        lastDefaultValue = null,
	        checked = null,
	        defaultChecked = null;
	      for (propKey in lastProps) {
	        var lastProp = lastProps[propKey];
	        if (lastProps.hasOwnProperty(propKey) && null != lastProp)
	          switch (propKey) {
	            case "checked":
	              break;
	            case "value":
	              break;
	            case "defaultValue":
	              lastDefaultValue = lastProp;
	            default:
	              nextProps.hasOwnProperty(propKey) ||
	                setProp(domElement, tag, propKey, null, nextProps, lastProp);
	          }
	      }
	      for (var propKey$221 in nextProps) {
	        var propKey = nextProps[propKey$221];
	        lastProp = lastProps[propKey$221];
	        if (
	          nextProps.hasOwnProperty(propKey$221) &&
	          (null != propKey || null != lastProp)
	        )
	          switch (propKey$221) {
	            case "type":
	              propKey !== lastProp && (viewTransitionMutationContext = true);
	              type = propKey;
	              break;
	            case "name":
	              propKey !== lastProp && (viewTransitionMutationContext = true);
	              name = propKey;
	              break;
	            case "checked":
	              propKey !== lastProp && (viewTransitionMutationContext = true);
	              checked = propKey;
	              break;
	            case "defaultChecked":
	              propKey !== lastProp && (viewTransitionMutationContext = true);
	              defaultChecked = propKey;
	              break;
	            case "value":
	              propKey !== lastProp && (viewTransitionMutationContext = true);
	              value = propKey;
	              break;
	            case "defaultValue":
	              propKey !== lastProp && (viewTransitionMutationContext = true);
	              defaultValue = propKey;
	              break;
	            case "children":
	            case "dangerouslySetInnerHTML":
	              if (null != propKey)
	                throw Error(formatProdErrorMessage(137, tag));
	              break;
	            default:
	              propKey !== lastProp &&
	                setProp(
	                  domElement,
	                  tag,
	                  propKey$221,
	                  propKey,
	                  nextProps,
	                  lastProp
	                );
	          }
	      }
	      updateInput(
	        domElement,
	        value,
	        defaultValue,
	        lastDefaultValue,
	        checked,
	        defaultChecked,
	        type,
	        name
	      );
	      return;
	    case "select":
	      propKey = value = defaultValue = propKey$221 = null;
	      for (type in lastProps)
	        if (
	          ((lastDefaultValue = lastProps[type]),
	          lastProps.hasOwnProperty(type) && null != lastDefaultValue)
	        )
	          switch (type) {
	            case "value":
	              break;
	            case "multiple":
	              propKey = lastDefaultValue;
	            default:
	              nextProps.hasOwnProperty(type) ||
	                setProp(
	                  domElement,
	                  tag,
	                  type,
	                  null,
	                  nextProps,
	                  lastDefaultValue
	                );
	          }
	      for (name in nextProps)
	        if (
	          ((type = nextProps[name]),
	          (lastDefaultValue = lastProps[name]),
	          nextProps.hasOwnProperty(name) &&
	            (null != type || null != lastDefaultValue))
	        )
	          switch (name) {
	            case "value":
	              type !== lastDefaultValue && (viewTransitionMutationContext = true);
	              propKey$221 = type;
	              break;
	            case "defaultValue":
	              type !== lastDefaultValue && (viewTransitionMutationContext = true);
	              defaultValue = type;
	              break;
	            case "multiple":
	              type !== lastDefaultValue && (viewTransitionMutationContext = true),
	                (value = type);
	            default:
	              type !== lastDefaultValue &&
	                setProp(
	                  domElement,
	                  tag,
	                  name,
	                  type,
	                  nextProps,
	                  lastDefaultValue
	                );
	          }
	      tag = defaultValue;
	      lastProps = value;
	      nextProps = propKey;
	      null != propKey$221
	        ? updateOptions(domElement, !!lastProps, propKey$221, false)
	        : !!nextProps !== !!lastProps &&
	          (null != tag
	            ? updateOptions(domElement, !!lastProps, tag, true)
	            : updateOptions(domElement, !!lastProps, lastProps ? [] : "", false));
	      return;
	    case "textarea":
	      propKey = propKey$221 = null;
	      for (defaultValue in lastProps)
	        if (
	          ((name = lastProps[defaultValue]),
	          lastProps.hasOwnProperty(defaultValue) &&
	            null != name &&
	            !nextProps.hasOwnProperty(defaultValue))
	        )
	          switch (defaultValue) {
	            case "value":
	              break;
	            case "children":
	              break;
	            default:
	              setProp(domElement, tag, defaultValue, null, nextProps, name);
	          }
	      for (value in nextProps)
	        if (
	          ((name = nextProps[value]),
	          (type = lastProps[value]),
	          nextProps.hasOwnProperty(value) && (null != name || null != type))
	        )
	          switch (value) {
	            case "value":
	              name !== type && (viewTransitionMutationContext = true);
	              propKey$221 = name;
	              break;
	            case "defaultValue":
	              name !== type && (viewTransitionMutationContext = true);
	              propKey = name;
	              break;
	            case "children":
	              break;
	            case "dangerouslySetInnerHTML":
	              if (null != name) throw Error(formatProdErrorMessage(91));
	              break;
	            default:
	              name !== type &&
	                setProp(domElement, tag, value, name, nextProps, type);
	          }
	      updateTextarea(domElement, propKey$221, propKey);
	      return;
	    case "option":
	      for (var propKey$237 in lastProps)
	        if (
	          ((propKey$221 = lastProps[propKey$237]),
	          lastProps.hasOwnProperty(propKey$237) &&
	            null != propKey$221 &&
	            !nextProps.hasOwnProperty(propKey$237))
	        )
	          switch (propKey$237) {
	            case "selected":
	              domElement.selected = false;
	              break;
	            default:
	              setProp(
	                domElement,
	                tag,
	                propKey$237,
	                null,
	                nextProps,
	                propKey$221
	              );
	          }
	      for (lastDefaultValue in nextProps)
	        if (
	          ((propKey$221 = nextProps[lastDefaultValue]),
	          (propKey = lastProps[lastDefaultValue]),
	          nextProps.hasOwnProperty(lastDefaultValue) &&
	            propKey$221 !== propKey &&
	            (null != propKey$221 || null != propKey))
	        )
	          switch (lastDefaultValue) {
	            case "selected":
	              propKey$221 !== propKey && (viewTransitionMutationContext = true);
	              domElement.selected =
	                propKey$221 &&
	                "function" !== typeof propKey$221 &&
	                "symbol" !== typeof propKey$221;
	              break;
	            default:
	              setProp(
	                domElement,
	                tag,
	                lastDefaultValue,
	                propKey$221,
	                nextProps,
	                propKey
	              );
	          }
	      return;
	    case "img":
	    case "link":
	    case "area":
	    case "base":
	    case "br":
	    case "col":
	    case "embed":
	    case "hr":
	    case "keygen":
	    case "meta":
	    case "param":
	    case "source":
	    case "track":
	    case "wbr":
	    case "menuitem":
	      for (var propKey$242 in lastProps)
	        (propKey$221 = lastProps[propKey$242]),
	          lastProps.hasOwnProperty(propKey$242) &&
	            null != propKey$221 &&
	            !nextProps.hasOwnProperty(propKey$242) &&
	            setProp(domElement, tag, propKey$242, null, nextProps, propKey$221);
	      for (checked in nextProps)
	        if (
	          ((propKey$221 = nextProps[checked]),
	          (propKey = lastProps[checked]),
	          nextProps.hasOwnProperty(checked) &&
	            propKey$221 !== propKey &&
	            (null != propKey$221 || null != propKey))
	        )
	          switch (checked) {
	            case "children":
	            case "dangerouslySetInnerHTML":
	              if (null != propKey$221)
	                throw Error(formatProdErrorMessage(137, tag));
	              break;
	            default:
	              setProp(
	                domElement,
	                tag,
	                checked,
	                propKey$221,
	                nextProps,
	                propKey
	              );
	          }
	      return;
	    default:
	      if (isCustomElement(tag)) {
	        for (var propKey$247 in lastProps)
	          (propKey$221 = lastProps[propKey$247]),
	            lastProps.hasOwnProperty(propKey$247) &&
	              void 0 !== propKey$221 &&
	              !nextProps.hasOwnProperty(propKey$247) &&
	              setPropOnCustomElement(
	                domElement,
	                tag,
	                propKey$247,
	                void 0,
	                nextProps,
	                propKey$221
	              );
	        for (defaultChecked in nextProps)
	          (propKey$221 = nextProps[defaultChecked]),
	            (propKey = lastProps[defaultChecked]),
	            !nextProps.hasOwnProperty(defaultChecked) ||
	              propKey$221 === propKey ||
	              (void 0 === propKey$221 && void 0 === propKey) ||
	              setPropOnCustomElement(
	                domElement,
	                tag,
	                defaultChecked,
	                propKey$221,
	                nextProps,
	                propKey
	              );
	        return;
	      }
	  }
	  for (var propKey$252 in lastProps)
	    (propKey$221 = lastProps[propKey$252]),
	      lastProps.hasOwnProperty(propKey$252) &&
	        null != propKey$221 &&
	        !nextProps.hasOwnProperty(propKey$252) &&
	        setProp(domElement, tag, propKey$252, null, nextProps, propKey$221);
	  for (lastProp in nextProps)
	    (propKey$221 = nextProps[lastProp]),
	      (propKey = lastProps[lastProp]),
	      !nextProps.hasOwnProperty(lastProp) ||
	        propKey$221 === propKey ||
	        (null == propKey$221 && null == propKey) ||
	        setProp(domElement, tag, lastProp, propKey$221, nextProps, propKey);
	}
	function isLikelyStaticResource(initiatorType) {
	  switch (initiatorType) {
	    case "css":
	    case "script":
	    case "font":
	    case "img":
	    case "image":
	    case "input":
	    case "link":
	      return true;
	    default:
	      return false;
	  }
	}
	function estimateBandwidth() {
	  if ("function" === typeof performance.getEntriesByType) {
	    for (
	      var count = 0,
	        bits = 0,
	        resourceEntries = performance.getEntriesByType("resource"),
	        i = 0;
	      i < resourceEntries.length;
	      i++
	    ) {
	      var entry = resourceEntries[i],
	        transferSize = entry.transferSize,
	        initiatorType = entry.initiatorType,
	        duration = entry.duration;
	      if (transferSize && duration && isLikelyStaticResource(initiatorType)) {
	        initiatorType = 0;
	        duration = entry.responseEnd;
	        for (i += 1; i < resourceEntries.length; i++) {
	          var overlapEntry = resourceEntries[i],
	            overlapStartTime = overlapEntry.startTime;
	          if (overlapStartTime > duration) break;
	          var overlapTransferSize = overlapEntry.transferSize,
	            overlapInitiatorType = overlapEntry.initiatorType;
	          overlapTransferSize &&
	            isLikelyStaticResource(overlapInitiatorType) &&
	            ((overlapEntry = overlapEntry.responseEnd),
	            (initiatorType +=
	              overlapTransferSize *
	              (overlapEntry < duration
	                ? 1
	                : (duration - overlapStartTime) /
	                  (overlapEntry - overlapStartTime))));
	        }
	        --i;
	        bits += (8 * (transferSize + initiatorType)) / (entry.duration / 1e3);
	        count++;
	        if (10 < count) break;
	      }
	    }
	    if (0 < count) return bits / count / 1e6;
	  }
	  return navigator.connection &&
	    ((count = navigator.connection.downlink), "number" === typeof count)
	    ? count
	    : 5;
	}
	var eventsEnabled = null,
	  selectionInformation = null;
	function getOwnerDocumentFromRootContainer(rootContainerElement) {
	  return 9 === rootContainerElement.nodeType
	    ? rootContainerElement
	    : rootContainerElement.ownerDocument;
	}
	function getOwnHostContext(namespaceURI) {
	  switch (namespaceURI) {
	    case "http://www.w3.org/2000/svg":
	      return 1;
	    case "http://www.w3.org/1998/Math/MathML":
	      return 2;
	    default:
	      return 0;
	  }
	}
	function getChildHostContextProd(parentNamespace, type) {
	  if (0 === parentNamespace)
	    switch (type) {
	      case "svg":
	        return 1;
	      case "math":
	        return 2;
	      default:
	        return 0;
	    }
	  return 1 === parentNamespace && "foreignObject" === type
	    ? 0
	    : parentNamespace;
	}
	function createHoistableInstance(
	  type,
	  props,
	  rootContainerInstance,
	  internalInstanceHandle
	) {
	  rootContainerInstance = getOwnerDocumentFromRootContainer(
	    rootContainerInstance
	  ).createElement(type);
	  rootContainerInstance[internalInstanceKey] = internalInstanceHandle;
	  rootContainerInstance[internalPropsKey] = props;
	  setInitialProperties(rootContainerInstance, type, props);
	  markNodeAsHoistable(rootContainerInstance);
	  return rootContainerInstance;
	}
	function shouldSetTextContent(type, props) {
	  return (
	    "textarea" === type ||
	    "noscript" === type ||
	    "string" === typeof props.children ||
	    "number" === typeof props.children ||
	    "bigint" === typeof props.children ||
	    ("object" === typeof props.dangerouslySetInnerHTML &&
	      null !== props.dangerouslySetInnerHTML &&
	      null != props.dangerouslySetInnerHTML.__html)
	  );
	}
	var currentPopstateTransitionEvent = null;
	function shouldAttemptEagerTransition() {
	  var event = window.event;
	  if (event && "popstate" === event.type) {
	    if (event === currentPopstateTransitionEvent) return false;
	    currentPopstateTransitionEvent = event;
	    return true;
	  }
	  currentPopstateTransitionEvent = null;
	  return false;
	}
	var scheduleTimeout = "function" === typeof setTimeout ? setTimeout : void 0,
	  cancelTimeout = "function" === typeof clearTimeout ? clearTimeout : void 0,
	  localPromise = "function" === typeof Promise ? Promise : void 0,
	  localRequestAnimationFrame =
	    "function" === typeof requestAnimationFrame
	      ? requestAnimationFrame
	      : scheduleTimeout,
	  scheduleMicrotask =
	    "function" === typeof queueMicrotask
	      ? queueMicrotask
	      : "undefined" !== typeof localPromise
	        ? function (callback) {
	            return localPromise
	              .resolve(null)
	              .then(callback)
	              .catch(handleErrorInNextTick);
	          }
	        : scheduleTimeout;
	function handleErrorInNextTick(error) {
	  setTimeout(function () {
	    throw error;
	  });
	}
	function isSingletonScope(type) {
	  return "head" === type;
	}
	function clearHydrationBoundary(parentInstance, hydrationInstance) {
	  var node = hydrationInstance,
	    depth = 0;
	  do {
	    var nextNode = node.nextSibling;
	    parentInstance.removeChild(node);
	    if (nextNode && 8 === nextNode.nodeType)
	      if (((node = nextNode.data), "/$" === node || "/&" === node)) {
	        if (0 === depth) {
	          parentInstance.removeChild(nextNode);
	          retryIfBlockedOn(hydrationInstance);
	          return;
	        }
	        depth--;
	      } else if (
	        "$" === node ||
	        "$?" === node ||
	        "$~" === node ||
	        "$!" === node ||
	        "&" === node
	      )
	        depth++;
	      else if ("html" === node)
	        clearSingletonPreambleContribution(
	          parentInstance.ownerDocument.documentElement
	        );
	      else if ("head" === node) {
	        node = parentInstance.ownerDocument.head;
	        clearSingletonPreambleContribution(node);
	        for (var node$jscomp$0 = node.firstChild; node$jscomp$0; ) {
	          var nextNode$jscomp$0 = node$jscomp$0.nextSibling,
	            nodeName = node$jscomp$0.nodeName;
	          node$jscomp$0[internalHoistableMarker] ||
	            "SCRIPT" === nodeName ||
	            "STYLE" === nodeName ||
	            ("LINK" === nodeName &&
	              "stylesheet" === node$jscomp$0.rel.toLowerCase()) ||
	            node.removeChild(node$jscomp$0);
	          node$jscomp$0 = nextNode$jscomp$0;
	        }
	      } else
	        "body" === node &&
	          clearSingletonPreambleContribution(parentInstance.ownerDocument.body);
	    node = nextNode;
	  } while (node);
	  retryIfBlockedOn(hydrationInstance);
	}
	function hideOrUnhideDehydratedBoundary(suspenseInstance, isHidden) {
	  var node = suspenseInstance;
	  suspenseInstance = 0;
	  do {
	    var nextNode = node.nextSibling;
	    1 === node.nodeType
	      ? isHidden
	        ? ((node._stashedDisplay = node.style.display),
	          (node.style.display = "none"))
	        : ((node.style.display = node._stashedDisplay || ""),
	          "" === node.getAttribute("style") && node.removeAttribute("style"))
	      : 3 === node.nodeType &&
	        (isHidden
	          ? ((node._stashedText = node.nodeValue), (node.nodeValue = ""))
	          : (node.nodeValue = node._stashedText || ""));
	    if (nextNode && 8 === nextNode.nodeType)
	      if (((node = nextNode.data), "/$" === node))
	        if (0 === suspenseInstance) break;
	        else suspenseInstance--;
	      else
	        ("$" !== node && "$?" !== node && "$~" !== node && "$!" !== node) ||
	          suspenseInstance++;
	    node = nextNode;
	  } while (node);
	}
	function applyViewTransitionName(instance, name, className) {
	  name = CSS.escape(name) !== name ? "r-" + btoa(name).replace(/=/g, "") : name;
	  instance.style.viewTransitionName = name;
	  null != className && (instance.style.viewTransitionClass = className);
	  className = getComputedStyle(instance);
	  if ("inline" === className.display) {
	    name = instance.getClientRects();
	    if (1 === name.length) var JSCompiler_inline_result = 1;
	    else
	      for (var i = (JSCompiler_inline_result = 0); i < name.length; i++) {
	        var rect = name[i];
	        0 < rect.width && 0 < rect.height && JSCompiler_inline_result++;
	      }
	    1 === JSCompiler_inline_result &&
	      ((instance = instance.style),
	      (instance.display = 1 === name.length ? "inline-block" : "block"),
	      (instance.marginTop = "-" + className.paddingTop),
	      (instance.marginBottom = "-" + className.paddingBottom));
	  }
	}
	function restoreViewTransitionName(instance, props) {
	  instance = instance.style;
	  props = props.style;
	  var viewTransitionName =
	    null != props
	      ? props.hasOwnProperty("viewTransitionName")
	        ? props.viewTransitionName
	        : props.hasOwnProperty("view-transition-name")
	          ? props["view-transition-name"]
	          : null
	      : null;
	  instance.viewTransitionName =
	    null == viewTransitionName || "boolean" === typeof viewTransitionName
	      ? ""
	      : ("" + viewTransitionName).trim();
	  viewTransitionName =
	    null != props
	      ? props.hasOwnProperty("viewTransitionClass")
	        ? props.viewTransitionClass
	        : props.hasOwnProperty("view-transition-class")
	          ? props["view-transition-class"]
	          : null
	      : null;
	  instance.viewTransitionClass =
	    null == viewTransitionName || "boolean" === typeof viewTransitionName
	      ? ""
	      : ("" + viewTransitionName).trim();
	  "inline-block" === instance.display &&
	    (null == props
	      ? (instance.display = instance.margin = "")
	      : ((viewTransitionName = props.display),
	        (instance.display =
	          null == viewTransitionName || "boolean" === typeof viewTransitionName
	            ? ""
	            : viewTransitionName),
	        (viewTransitionName = props.margin),
	        null != viewTransitionName
	          ? (instance.margin = viewTransitionName)
	          : ((viewTransitionName = props.hasOwnProperty("marginTop")
	              ? props.marginTop
	              : props["margin-top"]),
	            (instance.marginTop =
	              null == viewTransitionName ||
	              "boolean" === typeof viewTransitionName
	                ? ""
	                : viewTransitionName),
	            (props = props.hasOwnProperty("marginBottom")
	              ? props.marginBottom
	              : props["margin-bottom"]),
	            (instance.marginBottom =
	              null == props || "boolean" === typeof props ? "" : props))));
	}
	function createMeasurement(rect, computedStyle, element) {
	  element = element.ownerDocument.defaultView;
	  return {
	    rect: rect,
	    abs:
	      "absolute" === computedStyle.position ||
	      "fixed" === computedStyle.position,
	    clip:
	      "none" !== computedStyle.clipPath ||
	      "visible" !== computedStyle.overflow ||
	      "none" !== computedStyle.filter ||
	      "none" !== computedStyle.mask ||
	      "none" !== computedStyle.mask ||
	      "0px" !== computedStyle.borderRadius,
	    view:
	      0 <= rect.bottom &&
	      0 <= rect.right &&
	      rect.top <= element.innerHeight &&
	      rect.left <= element.innerWidth
	  };
	}
	function measureInstance(instance) {
	  var rect = instance.getBoundingClientRect(),
	    computedStyle = getComputedStyle(instance);
	  return createMeasurement(rect, computedStyle, instance);
	}
	function forceLayout(ownerDocument) {
	  return ownerDocument.documentElement.clientHeight;
	}
	function waitForImageToLoad(resolve) {
	  this.addEventListener("load", resolve);
	  this.addEventListener("error", resolve);
	}
	function startViewTransition(
	  suspendedState,
	  rootContainer,
	  transitionTypes,
	  mutationCallback,
	  layoutCallback,
	  afterMutationCallback,
	  spawnedWorkCallback,
	  passiveCallback,
	  errorCallback
	) {
	  var ownerDocument =
	    9 === rootContainer.nodeType ? rootContainer : rootContainer.ownerDocument;
	  try {
	    var transition = ownerDocument.startViewTransition({
	      update: function () {
	        var ownerWindow = ownerDocument.defaultView,
	          pendingNavigation =
	            ownerWindow.navigation && ownerWindow.navigation.transition,
	          previousFontLoadingStatus = ownerDocument.fonts.status;
	        mutationCallback();
	        var blockingPromises = [];
	        "loaded" === previousFontLoadingStatus &&
	          (forceLayout(ownerDocument),
	          "loading" === ownerDocument.fonts.status &&
	            blockingPromises.push(ownerDocument.fonts.ready));
	        previousFontLoadingStatus = blockingPromises.length;
	        if (null !== suspendedState)
	          for (
	            var suspenseyImages = suspendedState.suspenseyImages,
	              imgBytes = 0,
	              i = 0;
	            i < suspenseyImages.length;
	            i++
	          ) {
	            var suspenseyImage = suspenseyImages[i];
	            if (!suspenseyImage.complete) {
	              var rect = suspenseyImage.getBoundingClientRect();
	              if (
	                0 < rect.bottom &&
	                0 < rect.right &&
	                rect.top < ownerWindow.innerHeight &&
	                rect.left < ownerWindow.innerWidth
	              ) {
	                imgBytes += estimateImageBytes(suspenseyImage);
	                if (imgBytes > estimatedBytesWithinLimit) {
	                  blockingPromises.length = previousFontLoadingStatus;
	                  break;
	                }
	                suspenseyImage = new Promise(
	                  waitForImageToLoad.bind(suspenseyImage)
	                );
	                blockingPromises.push(suspenseyImage);
	              }
	            }
	          }
	        if (0 < blockingPromises.length)
	          return (
	            (ownerWindow = Promise.race([
	              Promise.all(blockingPromises),
	              new Promise(function (resolve) {
	                return setTimeout(resolve, 500);
	              })
	            ]).then(layoutCallback, layoutCallback)),
	            (pendingNavigation
	              ? Promise.allSettled([pendingNavigation.finished, ownerWindow])
	              : ownerWindow
	            ).then(afterMutationCallback, afterMutationCallback)
	          );
	        layoutCallback();
	        if (pendingNavigation)
	          return pendingNavigation.finished.then(
	            afterMutationCallback,
	            afterMutationCallback
	          );
	        afterMutationCallback();
	      },
	      types: transitionTypes
	    });
	    ownerDocument.__reactViewTransition = transition;
	    var viewTransitionAnimations = [];
	    transition.ready.then(
	      function () {
	        for (
	          var animations = ownerDocument.documentElement.getAnimations({
	              subtree: !0
	            }),
	            i = 0;
	          i < animations.length;
	          i++
	        ) {
	          var animation = animations[i],
	            effect = animation.effect,
	            pseudoElement = effect.pseudoElement;
	          if (
	            null != pseudoElement &&
	            pseudoElement.startsWith("::view-transition")
	          ) {
	            viewTransitionAnimations.push(animation);
	            animation = effect.getKeyframes();
	            for (
	              var height = (pseudoElement = void 0),
	                unchangedDimensions = !0,
	                j = 0;
	              j < animation.length;
	              j++
	            ) {
	              var keyframe = animation[j],
	                w = keyframe.width;
	              if (void 0 === pseudoElement) pseudoElement = w;
	              else if (pseudoElement !== w) {
	                unchangedDimensions = !1;
	                break;
	              }
	              w = keyframe.height;
	              if (void 0 === height) height = w;
	              else if (height !== w) {
	                unchangedDimensions = !1;
	                break;
	              }
	              delete keyframe.width;
	              delete keyframe.height;
	              "none" === keyframe.transform && delete keyframe.transform;
	            }
	            unchangedDimensions &&
	              void 0 !== pseudoElement &&
	              void 0 !== height &&
	              (effect.setKeyframes(animation),
	              (unchangedDimensions = getComputedStyle(
	                effect.target,
	                effect.pseudoElement
	              )),
	              unchangedDimensions.width !== pseudoElement ||
	                unchangedDimensions.height !== height) &&
	              ((unchangedDimensions = animation[0]),
	              (unchangedDimensions.width = pseudoElement),
	              (unchangedDimensions.height = height),
	              (unchangedDimensions = animation[animation.length - 1]),
	              (unchangedDimensions.width = pseudoElement),
	              (unchangedDimensions.height = height),
	              effect.setKeyframes(animation));
	          }
	        }
	        spawnedWorkCallback();
	      },
	      function (error) {
	        ownerDocument.__reactViewTransition === transition &&
	          (ownerDocument.__reactViewTransition = null);
	        try {
	          if ("object" === typeof error && null !== error)
	            switch (error.name) {
	              case "InvalidStateError":
	                if (
	                  "View transition was skipped because document visibility state is hidden." ===
	                    error.message ||
	                  "Skipping view transition because document visibility state has become hidden." ===
	                    error.message ||
	                  "Skipping view transition because viewport size changed." ===
	                    error.message ||
	                  "Transition was aborted because of invalid state" ===
	                    error.message
	                )
	                  error = null;
	            }
	          null !== error && errorCallback(error);
	        } finally {
	          mutationCallback(), layoutCallback(), spawnedWorkCallback();
	        }
	      }
	    );
	    transition.finished.finally(function () {
	      for (var i = 0; i < viewTransitionAnimations.length; i++)
	        viewTransitionAnimations[i].cancel();
	      ownerDocument.__reactViewTransition === transition &&
	        (ownerDocument.__reactViewTransition = null);
	      passiveCallback();
	    });
	    return transition;
	  } catch (x) {
	    return mutationCallback(), layoutCallback(), spawnedWorkCallback(), null;
	  }
	}
	function ViewTransitionPseudoElement(pseudo, name) {
	  this._scope = document.documentElement;
	  this._selector = "::view-transition-" + pseudo + "(" + name + ")";
	}
	ViewTransitionPseudoElement.prototype.animate = function (keyframes, options) {
	  options =
	    "number" === typeof options ? { duration: options } : assign({}, options);
	  options.pseudoElement = this._selector;
	  return this._scope.animate(keyframes, options);
	};
	ViewTransitionPseudoElement.prototype.getAnimations = function () {
	  for (
	    var scope = this._scope,
	      selector = this._selector,
	      animations = scope.getAnimations({ subtree: true }),
	      result = [],
	      i = 0;
	    i < animations.length;
	    i++
	  ) {
	    var effect = animations[i].effect;
	    null !== effect &&
	      effect.target === scope &&
	      effect.pseudoElement === selector &&
	      result.push(animations[i]);
	  }
	  return result;
	};
	ViewTransitionPseudoElement.prototype.getComputedStyle = function () {
	  return getComputedStyle(this._scope, this._selector);
	};
	function createViewTransitionInstance(name) {
	  return {
	    name: name,
	    group: new ViewTransitionPseudoElement("group", name),
	    imagePair: new ViewTransitionPseudoElement("image-pair", name),
	    old: new ViewTransitionPseudoElement("old", name),
	    new: new ViewTransitionPseudoElement("new", name)
	  };
	}
	function FragmentInstance(fragmentFiber) {
	  this._fragmentFiber = fragmentFiber;
	  this._observers = this._eventListeners = null;
	}
	FragmentInstance.prototype.addEventListener = function (
	  type,
	  listener,
	  optionsOrUseCapture
	) {
	  var signal = null,
	    cleanup = null;
	  if (
	    null != optionsOrUseCapture &&
	    "boolean" !== typeof optionsOrUseCapture &&
	    ((signal = optionsOrUseCapture.signal || null),
	    null !== signal && signal.aborted)
	  )
	    return;
	  null === this._eventListeners && (this._eventListeners = []);
	  var listeners = this._eventListeners;
	  if (
	    -1 === indexOfEventListener(listeners, type, listener, optionsOrUseCapture)
	  ) {
	    var fragmentInstance = this,
	      attachedListener = listener;
	    null != optionsOrUseCapture &&
	      "boolean" !== typeof optionsOrUseCapture &&
	      true === optionsOrUseCapture.once &&
	      (attachedListener = function (event) {
	        fragmentInstance.removeEventListener(
	          type,
	          listener,
	          optionsOrUseCapture
	        );
	        "function" === typeof listener
	          ? listener.call(this, event)
	          : listener.handleEvent(event);
	      });
	    null !== signal &&
	      ((cleanup = fragmentInstance.removeEventListener.bind(
	        fragmentInstance,
	        type,
	        listener,
	        optionsOrUseCapture
	      )),
	      signal.addEventListener("abort", cleanup, { once: true }),
	      (cleanup = signal.removeEventListener.bind(signal, "abort", cleanup)));
	    signal = getAttachOptions(optionsOrUseCapture);
	    listeners.push({
	      type: type,
	      listener: listener,
	      optionsOrUseCapture: optionsOrUseCapture,
	      attachedListener: attachedListener,
	      cleanup: cleanup
	    });
	    traverseVisibleInstancesAndTextInstances(
	      this._fragmentFiber.child,
	      false,
	      addEventListenerToChild,
	      type,
	      attachedListener,
	      signal
	    );
	  }
	  this._eventListeners = listeners;
	};
	function addEventListenerToChild(child, type, listener, optionsOrUseCapture) {
	  getInstanceFromHostFiber(child).addEventListener(
	    type,
	    listener,
	    optionsOrUseCapture
	  );
	  return false;
	}
	FragmentInstance.prototype.removeEventListener = function (
	  type,
	  listener,
	  optionsOrUseCapture
	) {
	  var listeners = this._eventListeners;
	  if (
	    null !== listeners &&
	    ((listener = indexOfEventListener(
	      listeners,
	      type,
	      listener,
	      optionsOrUseCapture
	    )),
	    -1 !== listener)
	  ) {
	    var _listeners$index = listeners[listener];
	    optionsOrUseCapture = _listeners$index.attachedListener;
	    var cleanup = _listeners$index.cleanup;
	    _listeners$index = getAttachOptions(_listeners$index.optionsOrUseCapture);
	    traverseVisibleInstancesAndTextInstances(
	      this._fragmentFiber.child,
	      false,
	      removeEventListenerFromChild,
	      type,
	      optionsOrUseCapture,
	      _listeners$index
	    );
	    listeners.splice(listener, 1);
	    null !== cleanup && cleanup();
	  }
	};
	function removeEventListenerFromChild(
	  child,
	  type,
	  listener,
	  optionsOrUseCapture
	) {
	  getInstanceFromHostFiber(child).removeEventListener(
	    type,
	    listener,
	    optionsOrUseCapture
	  );
	  return false;
	}
	function getAttachOptions(opts) {
	  return null != opts &&
	    "boolean" !== typeof opts &&
	    (true === opts.once || opts.signal instanceof AbortSignal)
	    ? { capture: opts.capture, passive: opts.passive }
	    : opts;
	}
	function normalizeListenerOptions(opts) {
	  return null == opts
	    ? "c=0"
	    : "boolean" === typeof opts
	      ? "c=" + (opts ? "1" : "0")
	      : "c=" + (opts.capture ? "1" : "0");
	}
	function indexOfEventListener(
	  eventListeners,
	  type,
	  listener,
	  optionsOrUseCapture
	) {
	  if (0 === eventListeners.length) return -1;
	  optionsOrUseCapture = normalizeListenerOptions(optionsOrUseCapture);
	  for (var i = 0; i < eventListeners.length; i++) {
	    var item = eventListeners[i];
	    if (
	      item.type === type &&
	      item.listener === listener &&
	      normalizeListenerOptions(item.optionsOrUseCapture) === optionsOrUseCapture
	    )
	      return i;
	  }
	  return -1;
	}
	FragmentInstance.prototype.dispatchEvent = function (event) {
	  var parentHostFiber = getFragmentParentInstanceOrContainerFiber(
	    this._fragmentFiber
	  );
	  if (null === parentHostFiber) return true;
	  parentHostFiber = getInstanceFromHostFiber(parentHostFiber);
	  var eventListeners = this._eventListeners;
	  if (
	    (null !== eventListeners && 0 < eventListeners.length) ||
	    !event.bubbles
	  ) {
	    var temp =
	      9 === parentHostFiber.nodeType
	        ? parentHostFiber.createComment("")
	        : document.createTextNode("");
	    if (eventListeners)
	      for (var i = 0; i < eventListeners.length; i++) {
	        var _eventListeners$i = eventListeners[i];
	        temp.addEventListener(
	          _eventListeners$i.type,
	          _eventListeners$i.attachedListener,
	          getAttachOptions(_eventListeners$i.optionsOrUseCapture)
	        );
	      }
	    parentHostFiber.appendChild(temp);
	    event = temp.dispatchEvent(event);
	    if (eventListeners)
	      for (i = 0; i < eventListeners.length; i++)
	        (_eventListeners$i = eventListeners[i]),
	          temp.removeEventListener(
	            _eventListeners$i.type,
	            _eventListeners$i.attachedListener,
	            getAttachOptions(_eventListeners$i.optionsOrUseCapture)
	          );
	    parentHostFiber.removeChild(temp);
	    return event;
	  }
	  return parentHostFiber.dispatchEvent(event);
	};
	FragmentInstance.prototype.focus = function (focusOptions) {
	  traverseVisibleInstancesAndTextInstances(
	    this._fragmentFiber.child,
	    true,
	    setFocusOnFiberIfFocusable,
	    focusOptions,
	    void 0,
	    void 0
	  );
	};
	function setFocusOnFiberIfFocusable(fiber, focusOptions) {
	  if (6 === fiber.tag) return false;
	  fiber = getInstanceFromHostFiber(fiber);
	  return setFocusIfFocusable(fiber, focusOptions);
	}
	FragmentInstance.prototype.focusLast = function (focusOptions) {
	  var children = [];
	  traverseVisibleInstancesAndTextInstances(
	    this._fragmentFiber.child,
	    true,
	    collectChildren,
	    children,
	    void 0,
	    void 0
	  );
	  for (
	    var i = children.length - 1;
	    0 <= i && !setFocusOnFiberIfFocusable(children[i], focusOptions);
	    i--
	  );
	};
	function collectChildren(child, collection) {
	  collection.push(child);
	  return false;
	}
	FragmentInstance.prototype.blur = function () {
	  var parentHostFiber = getFragmentParentInstanceOrContainerFiber(
	    this._fragmentFiber
	  );
	  null !== parentHostFiber &&
	    ((parentHostFiber = getInstanceFromHostFiber(parentHostFiber)),
	    (parentHostFiber =
	      getOwnerDocumentFromRootContainer(parentHostFiber).activeElement),
	    null !== parentHostFiber &&
	      traverseVisibleInstancesAndTextInstances(
	        this._fragmentFiber.child,
	        false,
	        blurActiveElementWithinFragment,
	        parentHostFiber,
	        void 0,
	        void 0
	      ));
	};
	function blurActiveElementWithinFragment(child, activeElement) {
	  if (6 === child.tag) return false;
	  child = getInstanceFromHostFiber(child);
	  return child === activeElement || child.contains(activeElement)
	    ? (activeElement.blur(), true)
	    : false;
	}
	FragmentInstance.prototype.observeUsing = function (observer) {
	  null === this._observers && (this._observers = new Set());
	  this._observers.add(observer);
	  traverseVisibleInstancesAndTextInstances(
	    this._fragmentFiber.child,
	    false,
	    observeChild,
	    observer,
	    void 0,
	    void 0
	  );
	};
	function observeChild(child, observer) {
	  if (6 === child.tag) return false;
	  child = getInstanceFromHostFiber(child);
	  observer.observe(child);
	  return false;
	}
	FragmentInstance.prototype.unobserveUsing = function (observer) {
	  var observers = this._observers;
	  if (null !== observers && observers.has(observer)) {
	    observers.delete(observer);
	    traverseVisibleInstancesAndTextInstances(
	      this._fragmentFiber.child,
	      false,
	      unobserveChild,
	      observer,
	      void 0,
	      void 0
	    );
	    for (
	      var i = (observers = 0);
	      i < pendingIntersectionUnobserves.length;
	      i++
	    ) {
	      var pending = pendingIntersectionUnobserves[i];
	      pending.fragmentInstance === this && pending.observer === observer
	        ? observer.unobserve(pending.instance)
	        : (pendingIntersectionUnobserves[observers++] = pending);
	    }
	    pendingIntersectionUnobserves.length = observers;
	  }
	};
	function unobserveChild(child, observer) {
	  if (6 === child.tag) return false;
	  child = getInstanceFromHostFiber(child);
	  observer.unobserve(child);
	  return false;
	}
	var pendingIntersectionUnobserves = [],
	  intersectionUnobserveScheduled = false;
	function schedulePendingIntersectionUnobserve(
	  fragmentInstance,
	  observer,
	  instance
	) {
	  pendingIntersectionUnobserves.push({
	    fragmentInstance: fragmentInstance,
	    observer: observer,
	    instance: instance
	  });
	  intersectionUnobserveScheduled ||
	    ((intersectionUnobserveScheduled = true),
	    requestPostPaintCallback(function () {
	      intersectionUnobserveScheduled = false;
	      var pending = pendingIntersectionUnobserves;
	      pendingIntersectionUnobserves = [];
	      for (var i = 0; i < pending.length; i++) {
	        var item = pending[i];
	        item.observer.unobserve(item.instance);
	      }
	    }));
	}
	FragmentInstance.prototype.getClientRects = function () {
	  var rects = [];
	  traverseVisibleInstancesAndTextInstances(
	    this._fragmentFiber.child,
	    false,
	    collectClientRects,
	    rects,
	    void 0,
	    void 0
	  );
	  return rects;
	};
	function collectClientRects(child, rects) {
	  if (6 === child.tag) {
	    child = child.stateNode;
	    var range = child.ownerDocument.createRange();
	    range.selectNodeContents(child);
	    rects.push.apply(rects, range.getClientRects());
	  } else
	    (child = getInstanceFromHostFiber(child)),
	      rects.push.apply(rects, child.getClientRects());
	  return false;
	}
	FragmentInstance.prototype.getRootNode = function (getRootNodeOptions) {
	  var parentHostFiber = getFragmentParentInstanceOrContainerFiber(
	    this._fragmentFiber
	  );
	  return null === parentHostFiber
	    ? this
	    : getInstanceFromHostFiber(parentHostFiber).getRootNode(getRootNodeOptions);
	};
	FragmentInstance.prototype.compareDocumentPosition = function (otherNode) {
	  var parentHostFiber = getFragmentParentInstanceOrContainerFiber(
	    this._fragmentFiber
	  );
	  if (null === parentHostFiber) return Node.DOCUMENT_POSITION_DISCONNECTED;
	  var children = [];
	  traverseVisibleInstancesAndTextInstances(
	    this._fragmentFiber.child,
	    false,
	    collectChildren,
	    children,
	    void 0,
	    void 0
	  );
	  var parentHostInstance = getInstanceFromHostFiber(parentHostFiber);
	  if (0 === children.length) {
	    children = parentHostInstance;
	    if (fiberIsPortaledIntoHost(this._fragmentFiber)) {
	      a: {
	        for (
	          parentHostFiber = this._fragmentFiber.return;
	          null !== parentHostFiber;

	        ) {
	          if (4 === parentHostFiber.tag) {
	            parentHostFiber = parentHostFiber.stateNode.containerInfo;
	            break a;
	          }
	          if (
	            3 === parentHostFiber.tag ||
	            5 === parentHostFiber.tag ||
	            27 === parentHostFiber.tag
	          )
	            break;
	          parentHostFiber = parentHostFiber.return;
	        }
	        parentHostFiber = null;
	      }
	      null != parentHostFiber && (children = parentHostFiber);
	    }
	    parentHostFiber = this._fragmentFiber;
	    var result = (parentHostInstance =
	      children.compareDocumentPosition(otherNode));
	    children === otherNode
	      ? (result = Node.DOCUMENT_POSITION_CONTAINS)
	      : parentHostInstance & Node.DOCUMENT_POSITION_CONTAINED_BY &&
	        ((children =
	          getFragmentInstanceOrTextInstanceSiblings(parentHostFiber)[1]),
	        null === children
	          ? (result = Node.DOCUMENT_POSITION_PRECEDING)
	          : ((otherNode =
	              getInstanceFromHostFiber(children).compareDocumentPosition(
	                otherNode
	              )),
	            (result =
	              0 === otherNode || otherNode & Node.DOCUMENT_POSITION_FOLLOWING
	                ? Node.DOCUMENT_POSITION_FOLLOWING
	                : Node.DOCUMENT_POSITION_PRECEDING)));
	    return (result |= Node.DOCUMENT_POSITION_IMPLEMENTATION_SPECIFIC);
	  }
	  parentHostFiber = getInstanceFromHostFiber(children[0]);
	  result = getInstanceFromHostFiber(children[children.length - 1]);
	  var parentHostInstanceFromDOM = fiberIsPortaledIntoHost(this._fragmentFiber)
	    ? parentHostFiber.parentElement
	    : parentHostInstance;
	  if (null == parentHostInstanceFromDOM)
	    return Node.DOCUMENT_POSITION_DISCONNECTED;
	  parentHostInstance =
	    parentHostInstanceFromDOM.compareDocumentPosition(parentHostFiber) &
	    Node.DOCUMENT_POSITION_CONTAINED_BY;
	  parentHostInstanceFromDOM =
	    parentHostInstanceFromDOM.compareDocumentPosition(result) &
	    Node.DOCUMENT_POSITION_CONTAINED_BY;
	  var firstResult = parentHostFiber.compareDocumentPosition(otherNode),
	    lastResult = result.compareDocumentPosition(otherNode),
	    otherNodeIsWithinFirstOrLastChild =
	      firstResult & Node.DOCUMENT_POSITION_CONTAINED_BY ||
	      lastResult & Node.DOCUMENT_POSITION_CONTAINED_BY;
	  lastResult =
	    parentHostInstance &&
	    parentHostInstanceFromDOM &&
	    firstResult & Node.DOCUMENT_POSITION_FOLLOWING &&
	    lastResult & Node.DOCUMENT_POSITION_PRECEDING;
	  parentHostFiber =
	    (parentHostInstance && parentHostFiber === otherNode) ||
	    (parentHostInstanceFromDOM && result === otherNode) ||
	    otherNodeIsWithinFirstOrLastChild ||
	    lastResult
	      ? Node.DOCUMENT_POSITION_CONTAINED_BY
	      : (!parentHostInstance && parentHostFiber === otherNode) ||
	          (!parentHostInstanceFromDOM && result === otherNode)
	        ? Node.DOCUMENT_POSITION_IMPLEMENTATION_SPECIFIC
	        : firstResult;
	  return parentHostFiber & Node.DOCUMENT_POSITION_DISCONNECTED ||
	    parentHostFiber & Node.DOCUMENT_POSITION_IMPLEMENTATION_SPECIFIC ||
	    validateDocumentPositionWithFiberTree(
	      parentHostFiber,
	      this._fragmentFiber,
	      children[0],
	      children[children.length - 1],
	      otherNode
	    )
	    ? parentHostFiber
	    : Node.DOCUMENT_POSITION_IMPLEMENTATION_SPECIFIC;
	};
	function validateDocumentPositionWithFiberTree(
	  documentPosition,
	  fragmentFiber,
	  precedingBoundaryFiber,
	  followingBoundaryFiber,
	  otherNode
	) {
	  var otherFiber = getClosestInstanceFromNode(otherNode);
	  if (documentPosition & Node.DOCUMENT_POSITION_CONTAINED_BY) {
	    if ((precedingBoundaryFiber = !!otherFiber))
	      a: {
	        for (; null !== otherFiber; ) {
	          if (
	            7 === otherFiber.tag &&
	            (otherFiber === fragmentFiber ||
	              otherFiber.alternate === fragmentFiber)
	          ) {
	            precedingBoundaryFiber = true;
	            break a;
	          }
	          otherFiber = otherFiber.return;
	        }
	        precedingBoundaryFiber = false;
	      }
	    return precedingBoundaryFiber;
	  }
	  if (documentPosition & Node.DOCUMENT_POSITION_CONTAINS) {
	    if (null === otherFiber)
	      return (
	        (otherFiber = otherNode.ownerDocument),
	        otherNode === otherFiber ||
	          otherNode === otherFiber.documentElement ||
	          otherNode === otherFiber.body
	      );
	    a: {
	      otherFiber = fragmentFiber;
	      for (
	        fragmentFiber =
	          getFragmentParentInstanceOrContainerFiber(fragmentFiber);
	        null !== otherFiber;

	      ) {
	        if (
	          !(
	            (5 !== otherFiber.tag &&
	              3 !== otherFiber.tag &&
	              27 !== otherFiber.tag) ||
	            (otherFiber !== fragmentFiber &&
	              otherFiber.alternate !== fragmentFiber)
	          )
	        ) {
	          otherFiber = true;
	          break a;
	        }
	        otherFiber = otherFiber.return;
	      }
	      otherFiber = false;
	    }
	    return otherFiber;
	  }
	  return documentPosition & Node.DOCUMENT_POSITION_PRECEDING
	    ? ((fragmentFiber = !!otherFiber) &&
	        !(fragmentFiber = otherFiber === precedingBoundaryFiber) &&
	        ((fragmentFiber = getLowestCommonAncestor(
	          precedingBoundaryFiber,
	          otherFiber,
	          getParentForFragmentAncestors
	        )),
	        null === fragmentFiber
	          ? (fragmentFiber = false)
	          : (traverseVisibleInstancesAndTextInstances(
	              fragmentFiber,
	              true,
	              isFiberPrecedingCheck,
	              otherFiber,
	              precedingBoundaryFiber
	            ),
	            (otherFiber = searchTarget),
	            (searchTarget = null),
	            (fragmentFiber = null !== otherFiber))),
	      fragmentFiber)
	    : documentPosition & Node.DOCUMENT_POSITION_FOLLOWING
	      ? ((fragmentFiber = !!otherFiber) &&
	          !(fragmentFiber = otherFiber === followingBoundaryFiber) &&
	          ((fragmentFiber = getLowestCommonAncestor(
	            followingBoundaryFiber,
	            otherFiber,
	            getParentForFragmentAncestors
	          )),
	          null === fragmentFiber
	            ? (fragmentFiber = false)
	            : (traverseVisibleInstancesAndTextInstances(
	                fragmentFiber,
	                true,
	                isFiberFollowingCheck,
	                otherFiber,
	                followingBoundaryFiber
	              ),
	              (otherFiber = searchTarget),
	              (searchBoundary = searchTarget = null),
	              (fragmentFiber = null !== otherFiber))),
	        fragmentFiber)
	      : false;
	}
	function scrollTextNodeIntoView(textNode, resolvedAlignToTop) {
	  var range = textNode.ownerDocument.createRange();
	  range.selectNodeContents(textNode);
	  textNode = range.getBoundingClientRect();
	  window.scrollTo(
	    window.scrollX + textNode.left,
	    resolvedAlignToTop
	      ? window.scrollY + textNode.top
	      : window.scrollY + textNode.bottom - window.innerHeight
	  );
	}
	FragmentInstance.prototype.scrollIntoView = function (alignToTop) {
	  if ("object" === typeof alignToTop) throw Error(formatProdErrorMessage(566));
	  var children = [];
	  traverseVisibleInstancesAndTextInstances(
	    this._fragmentFiber.child,
	    false,
	    collectChildren,
	    children,
	    void 0,
	    void 0
	  );
	  var resolvedAlignToTop = false !== alignToTop;
	  if (0 === children.length) {
	    var hostSiblings = getFragmentInstanceOrTextInstanceSiblings(
	      this._fragmentFiber
	    );
	    hostSiblings = resolvedAlignToTop
	      ? hostSiblings[1] ||
	        hostSiblings[0] ||
	        getFragmentParentInstanceOrContainerFiber(this._fragmentFiber)
	      : hostSiblings[0] || hostSiblings[1];
	    if (null === hostSiblings) return;
	    if (6 === hostSiblings.tag) {
	      alignToTop = getInstanceFromHostFiber(hostSiblings);
	      scrollTextNodeIntoView(alignToTop, resolvedAlignToTop);
	      return;
	    }
	    hostSiblings = getInstanceFromHostFiber(hostSiblings);
	    if (9 !== hostSiblings.nodeType) {
	      if (11 === hostSiblings.nodeType) {
	        resolvedAlignToTop = "host" in hostSiblings ? hostSiblings.host : null;
	        null !== resolvedAlignToTop &&
	          resolvedAlignToTop.scrollIntoView(alignToTop);
	        return;
	      }
	      hostSiblings.scrollIntoView(alignToTop);
	    }
	  }
	  for (
	    hostSiblings = resolvedAlignToTop ? children.length - 1 : 0;
	    hostSiblings !== (resolvedAlignToTop ? -1 : children.length);

	  ) {
	    var child = children[hostSiblings];
	    6 === child.tag
	      ? ((child = getInstanceFromHostFiber(child)),
	        scrollTextNodeIntoView(child, resolvedAlignToTop))
	      : getInstanceFromHostFiber(child).scrollIntoView(alignToTop);
	    hostSiblings += resolvedAlignToTop ? -1 : 1;
	  }
	};
	function addFragmentHandleToFiber(child, fragmentInstance) {
	  child = getInstanceFromHostFiber(child);
	  addFragmentHandleToInstance(child, fragmentInstance);
	  return false;
	}
	function addFragmentHandleToInstance(instance, fragmentInstance) {
	  null == instance.reactFragments && (instance.reactFragments = new Set());
	  instance.reactFragments.add(fragmentInstance);
	}
	function commitNewChildToFragmentInstance(childInstance, fragmentInstance) {
	  var eventListeners = fragmentInstance._eventListeners;
	  if (null !== eventListeners)
	    for (var i$jscomp$0 = 0; i$jscomp$0 < eventListeners.length; i$jscomp$0++) {
	      var _eventListeners$i3 = eventListeners[i$jscomp$0];
	      childInstance.addEventListener(
	        _eventListeners$i3.type,
	        _eventListeners$i3.attachedListener,
	        getAttachOptions(_eventListeners$i3.optionsOrUseCapture)
	      );
	    }
	  3 !== childInstance.nodeType &&
	    ((eventListeners = fragmentInstance._observers),
	    null !== eventListeners &&
	      eventListeners.forEach(function (observer) {
	        for (
	          var writeIdx = 0, i = 0;
	          i < pendingIntersectionUnobserves.length;
	          i++
	        ) {
	          var pending = pendingIntersectionUnobserves[i];
	          if (
	            pending.fragmentInstance !== fragmentInstance ||
	            pending.observer !== observer ||
	            pending.instance !== childInstance
	          )
	            pendingIntersectionUnobserves[writeIdx++] = pending;
	        }
	        pendingIntersectionUnobserves.length = writeIdx;
	        observer.observe(childInstance);
	      }),
	    addFragmentHandleToInstance(childInstance, fragmentInstance));
	}
	function deleteChildFromFragmentInstance(childInstance, fragmentInstance) {
	  var eventListeners = fragmentInstance._eventListeners;
	  if (null !== eventListeners)
	    for (var i = 0; i < eventListeners.length; i++) {
	      var _eventListeners$i4 = eventListeners[i];
	      childInstance.removeEventListener(
	        _eventListeners$i4.type,
	        _eventListeners$i4.attachedListener,
	        getAttachOptions(_eventListeners$i4.optionsOrUseCapture)
	      );
	    }
	  3 !== childInstance.nodeType &&
	    ((eventListeners = fragmentInstance._observers),
	    null !== eventListeners &&
	      eventListeners.forEach(function (observer) {
	        "string" === typeof observer.rootMargin
	          ? schedulePendingIntersectionUnobserve(
	              fragmentInstance,
	              observer,
	              childInstance
	            )
	          : observer.unobserve(childInstance);
	      }),
	    null != childInstance.reactFragments &&
	      childInstance.reactFragments.delete(fragmentInstance));
	}
	function clearContainerSparingly(container) {
	  var nextNode = container.firstChild;
	  nextNode && 10 === nextNode.nodeType && (nextNode = nextNode.nextSibling);
	  for (; nextNode; ) {
	    var node = nextNode;
	    nextNode = nextNode.nextSibling;
	    switch (node.nodeName) {
	      case "HTML":
	      case "HEAD":
	      case "BODY":
	        clearContainerSparingly(node);
	        detachDeletedInstance(node);
	        continue;
	      case "SCRIPT":
	      case "STYLE":
	        continue;
	      case "LINK":
	        if ("stylesheet" === node.rel.toLowerCase()) continue;
	    }
	    container.removeChild(node);
	  }
	}
	function canHydrateInstance(instance, type, props, inRootOrSingleton) {
	  for (; 1 === instance.nodeType; ) {
	    var anyProps = props;
	    if (instance.nodeName.toLowerCase() !== type.toLowerCase()) {
	      if (
	        !inRootOrSingleton &&
	        ("INPUT" !== instance.nodeName || "hidden" !== instance.type)
	      )
	        break;
	    } else if (!inRootOrSingleton)
	      if ("input" === type && "hidden" === instance.type) {
	        var name = null == anyProps.name ? null : "" + anyProps.name;
	        if (
	          "hidden" === anyProps.type &&
	          instance.getAttribute("name") === name
	        )
	          return instance;
	      } else return instance;
	    else if (!instance[internalHoistableMarker])
	      switch (type) {
	        case "meta":
	          if (!instance.hasAttribute("itemprop")) break;
	          return instance;
	        case "link":
	          name = instance.getAttribute("rel");
	          if ("stylesheet" === name && instance.hasAttribute("data-precedence"))
	            break;
	          else if (
	            name !== anyProps.rel ||
	            instance.getAttribute("href") !==
	              (null == anyProps.href || "" === anyProps.href
	                ? null
	                : anyProps.href) ||
	            instance.getAttribute("crossorigin") !==
	              (null == anyProps.crossOrigin ? null : anyProps.crossOrigin) ||
	            instance.getAttribute("title") !==
	              (null == anyProps.title ? null : anyProps.title)
	          )
	            break;
	          return instance;
	        case "style":
	          if (instance.hasAttribute("data-precedence")) break;
	          return instance;
	        case "script":
	          name = instance.getAttribute("src");
	          if (
	            (name !== (null == anyProps.src ? null : anyProps.src) ||
	              instance.getAttribute("type") !==
	                (null == anyProps.type ? null : anyProps.type) ||
	              instance.getAttribute("crossorigin") !==
	                (null == anyProps.crossOrigin ? null : anyProps.crossOrigin)) &&
	            name &&
	            instance.hasAttribute("async") &&
	            !instance.hasAttribute("itemprop")
	          )
	            break;
	          return instance;
	        default:
	          return instance;
	      }
	    instance = getNextHydratable(instance.nextSibling);
	    if (null === instance) break;
	  }
	  return null;
	}
	function canHydrateTextInstance(instance, text, inRootOrSingleton) {
	  if ("" === text) return null;
	  for (; 3 !== instance.nodeType; ) {
	    if (
	      (1 !== instance.nodeType ||
	        "INPUT" !== instance.nodeName ||
	        "hidden" !== instance.type) &&
	      !inRootOrSingleton
	    )
	      return null;
	    instance = getNextHydratable(instance.nextSibling);
	    if (null === instance) return null;
	  }
	  return instance;
	}
	function canHydrateHydrationBoundary(instance, inRootOrSingleton) {
	  for (; 8 !== instance.nodeType; ) {
	    if (
	      (1 !== instance.nodeType ||
	        "INPUT" !== instance.nodeName ||
	        "hidden" !== instance.type) &&
	      !inRootOrSingleton
	    )
	      return null;
	    instance = getNextHydratable(instance.nextSibling);
	    if (null === instance) return null;
	  }
	  return instance;
	}
	function isSuspenseInstancePending(instance) {
	  return "$?" === instance.data || "$~" === instance.data;
	}
	function isSuspenseInstanceFallback(instance) {
	  return (
	    "$!" === instance.data ||
	    ("$?" === instance.data && "loading" !== instance.ownerDocument.readyState)
	  );
	}
	function registerSuspenseInstanceRetry(instance, callback) {
	  var ownerDocument = instance.ownerDocument;
	  if ("$~" === instance.data) instance._reactRetry = callback;
	  else if ("$?" !== instance.data || "loading" !== ownerDocument.readyState)
	    callback();
	  else {
	    var listener = function () {
	      callback();
	      ownerDocument.removeEventListener("DOMContentLoaded", listener);
	    };
	    ownerDocument.addEventListener("DOMContentLoaded", listener);
	    instance._reactRetry = listener;
	  }
	}
	function getNextHydratable(node) {
	  for (; null != node; node = node.nextSibling) {
	    var nodeType = node.nodeType;
	    if (1 === nodeType || 3 === nodeType) break;
	    if (8 === nodeType) {
	      nodeType = node.data;
	      if (
	        "$" === nodeType ||
	        "$!" === nodeType ||
	        "$?" === nodeType ||
	        "$~" === nodeType ||
	        "&" === nodeType ||
	        "F!" === nodeType ||
	        "F" === nodeType
	      )
	        break;
	      if ("/$" === nodeType || "/&" === nodeType) return null;
	    }
	  }
	  return node;
	}
	var previousHydratableOnEnteringScopedSingleton = null;
	function getNextHydratableInstanceAfterHydrationBoundary(hydrationInstance) {
	  hydrationInstance = hydrationInstance.nextSibling;
	  for (var depth = 0; hydrationInstance; ) {
	    if (8 === hydrationInstance.nodeType) {
	      var data = hydrationInstance.data;
	      if ("/$" === data || "/&" === data) {
	        if (0 === depth)
	          return getNextHydratable(hydrationInstance.nextSibling);
	        depth--;
	      } else
	        ("$" !== data &&
	          "$!" !== data &&
	          "$?" !== data &&
	          "$~" !== data &&
	          "&" !== data) ||
	          depth++;
	    }
	    hydrationInstance = hydrationInstance.nextSibling;
	  }
	  return null;
	}
	function getParentHydrationBoundary(targetInstance) {
	  targetInstance = targetInstance.previousSibling;
	  for (var depth = 0; targetInstance; ) {
	    if (8 === targetInstance.nodeType) {
	      var data = targetInstance.data;
	      if (
	        "$" === data ||
	        "$!" === data ||
	        "$?" === data ||
	        "$~" === data ||
	        "&" === data
	      ) {
	        if (0 === depth) return targetInstance;
	        depth--;
	      } else ("/$" !== data && "/&" !== data) || depth++;
	    }
	    targetInstance = targetInstance.previousSibling;
	  }
	  return null;
	}
	function setFocusIfFocusable(node, focusOptions) {
	  function handleFocus() {
	    didFocus = true;
	  }
	  if (node.ownerDocument.activeElement === node) return true;
	  var didFocus = false;
	  try {
	    node.ownerDocument.addEventListener("focus", handleFocus, !0),
	      (node.focus || HTMLElement.prototype.focus).call(node, focusOptions);
	  } finally {
	    node.ownerDocument.removeEventListener("focus", handleFocus, true);
	  }
	  return didFocus;
	}
	function requestPostPaintCallback(callback) {
	  localRequestAnimationFrame(function () {
	    localRequestAnimationFrame(function (time) {
	      return callback(time);
	    });
	  });
	}
	function resolveSingletonInstance(type, props, rootContainerInstance) {
	  props = getOwnerDocumentFromRootContainer(rootContainerInstance);
	  switch (type) {
	    case "html":
	      type = props.documentElement;
	      if (!type) throw Error(formatProdErrorMessage(452));
	      return type;
	    case "head":
	      type = props.head;
	      if (!type) throw Error(formatProdErrorMessage(453));
	      return type;
	    case "body":
	      type = props.body;
	      if (!type) throw Error(formatProdErrorMessage(454));
	      return type;
	    default:
	      throw Error(formatProdErrorMessage(451));
	  }
	}
	function releaseSingletonInstance(instance, type, props) {
	  for (var propKey in props) {
	    var propValue = props[propKey];
	    props.hasOwnProperty(propKey) &&
	      null != propValue &&
	      setProp(instance, type, propKey, null, emptyProps, propValue);
	  }
	  null != props.dangerouslySetInnerHTML && (instance.textContent = "");
	  instance.onclick === noop$1 && (instance.onclick = null);
	  detachDeletedInstance(instance);
	}
	function clearSingletonPreambleContribution(instance) {
	  for (var attributes = instance.attributes; attributes.length; )
	    instance.removeAttributeNode(attributes[0]);
	  detachDeletedInstance(instance);
	}
	var preloadPropsMap = new Map(),
	  preconnectsSet = new Set();
	function getHoistableRoot(container) {
	  if ("function" === typeof container.getRootNode) {
	    var rootNode = container.getRootNode();
	    if (9 === rootNode.nodeType || 11 === rootNode.nodeType) return rootNode;
	  }
	  return 9 === container.nodeType ? container : container.ownerDocument;
	}
	var previousDispatcher = ReactDOMSharedInternals.d;
	ReactDOMSharedInternals.d = {
	  f: flushSyncWork,
	  r: requestFormReset,
	  D: prefetchDNS,
	  C: preconnect,
	  L: preload,
	  m: preloadModule,
	  X: preinitScript,
	  S: preinitStyle,
	  M: preinitModuleScript
	};
	function flushSyncWork() {
	  var previousWasRendering = previousDispatcher.f(),
	    wasRendering = flushSyncWork$1();
	  return previousWasRendering || wasRendering;
	}
	function requestFormReset(form) {
	  var formInst = getInstanceFromNode(form);
	  null !== formInst && 5 === formInst.tag && "form" === formInst.type
	    ? requestFormReset$1(formInst)
	    : previousDispatcher.r(form);
	}
	var globalDocument = "undefined" === typeof document ? null : document;
	function preconnectAs(rel, href, crossOrigin) {
	  var ownerDocument = globalDocument;
	  if (ownerDocument && "string" === typeof href && href) {
	    var limitedEscapedHref =
	      escapeSelectorAttributeValueInsideDoubleQuotes(href);
	    limitedEscapedHref =
	      'link[rel="' + rel + '"][href="' + limitedEscapedHref + '"]';
	    "string" === typeof crossOrigin &&
	      (limitedEscapedHref += '[crossorigin="' + crossOrigin + '"]');
	    preconnectsSet.has(limitedEscapedHref) ||
	      (preconnectsSet.add(limitedEscapedHref),
	      (rel = { rel: rel, crossOrigin: crossOrigin, href: href }),
	      null === ownerDocument.querySelector(limitedEscapedHref) &&
	        ((href = ownerDocument.createElement("link")),
	        setInitialProperties(href, "link", rel),
	        markNodeAsHoistable(href),
	        ownerDocument.head.appendChild(href)));
	  }
	}
	function prefetchDNS(href) {
	  previousDispatcher.D(href);
	  preconnectAs("dns-prefetch", href, null);
	}
	function preconnect(href, crossOrigin) {
	  previousDispatcher.C(href, crossOrigin);
	  preconnectAs("preconnect", href, crossOrigin);
	}
	function preload(href, as, options) {
	  previousDispatcher.L(href, as, options);
	  var ownerDocument = globalDocument;
	  if (ownerDocument && href && as) {
	    var preloadSelector =
	      'link[rel="preload"][as="' +
	      escapeSelectorAttributeValueInsideDoubleQuotes(as) +
	      '"]';
	    "image" === as
	      ? options && options.imageSrcSet
	        ? ((preloadSelector +=
	            '[imagesrcset="' +
	            escapeSelectorAttributeValueInsideDoubleQuotes(
	              options.imageSrcSet
	            ) +
	            '"]'),
	          "string" === typeof options.imageSizes &&
	            (preloadSelector +=
	              '[imagesizes="' +
	              escapeSelectorAttributeValueInsideDoubleQuotes(
	                options.imageSizes
	              ) +
	              '"]'))
	        : (preloadSelector +=
	            '[href="' +
	            escapeSelectorAttributeValueInsideDoubleQuotes(href) +
	            '"]')
	      : (preloadSelector +=
	          '[href="' +
	          escapeSelectorAttributeValueInsideDoubleQuotes(href) +
	          '"]');
	    var key = preloadSelector;
	    switch (as) {
	      case "style":
	        key = getStyleKey(href);
	        break;
	      case "script":
	        key = getScriptKey(href);
	    }
	    if (
	      !(
	        preloadPropsMap.has(key) ||
	        ((href = assign(
	          {
	            rel: "preload",
	            href:
	              "image" === as && options && options.imageSrcSet ? void 0 : href,
	            as: as
	          },
	          options
	        )),
	        preloadPropsMap.set(key, href),
	        null !== ownerDocument.querySelector(preloadSelector) ||
	          ("style" === as &&
	            ownerDocument.querySelector(getStylesheetSelectorFromKey(key))) ||
	          ("script" === as &&
	            ownerDocument.querySelector(getScriptSelectorFromKey(key))))
	      )
	    ) {
	      var instance = ownerDocument.createElement("link");
	      setInitialProperties(instance, "link", href);
	      "style" === as &&
	        ((instance[internalLoadPendingKey] = true),
	        (instance.onload = instance.onerror =
	          function () {
	            clearPendingLoadOnNode(instance);
	          }));
	      markNodeAsHoistable(instance);
	      ownerDocument.head.appendChild(instance);
	    }
	  }
	}
	function preloadModule(href, options) {
	  previousDispatcher.m(href, options);
	  var ownerDocument = globalDocument;
	  if (ownerDocument && href) {
	    var as = options && "string" === typeof options.as ? options.as : "script",
	      preloadSelector =
	        'link[rel="modulepreload"][as="' +
	        escapeSelectorAttributeValueInsideDoubleQuotes(as) +
	        '"][href="' +
	        escapeSelectorAttributeValueInsideDoubleQuotes(href) +
	        '"]',
	      key = preloadSelector;
	    switch (as) {
	      case "audioworklet":
	      case "paintworklet":
	      case "serviceworker":
	      case "sharedworker":
	      case "worker":
	      case "script":
	        key = getScriptKey(href);
	    }
	    if (
	      !preloadPropsMap.has(key) &&
	      ((href = assign({ rel: "modulepreload", href: href }, options)),
	      preloadPropsMap.set(key, href),
	      null === ownerDocument.querySelector(preloadSelector))
	    ) {
	      switch (as) {
	        case "audioworklet":
	        case "paintworklet":
	        case "serviceworker":
	        case "sharedworker":
	        case "worker":
	        case "script":
	          if (ownerDocument.querySelector(getScriptSelectorFromKey(key)))
	            return;
	      }
	      as = ownerDocument.createElement("link");
	      setInitialProperties(as, "link", href);
	      markNodeAsHoistable(as);
	      ownerDocument.head.appendChild(as);
	    }
	  }
	}
	function preinitStyle(href, precedence, options) {
	  previousDispatcher.S(href, precedence, options);
	  var ownerDocument = globalDocument;
	  if (ownerDocument && href) {
	    var styles = getResourcesFromRoot(ownerDocument).hoistableStyles,
	      key = getStyleKey(href);
	    precedence = precedence || "default";
	    var resource = styles.get(key);
	    if (!resource) {
	      var state = { loading: 0, preload: null };
	      if (
	        (resource = ownerDocument.querySelector(
	          getStylesheetSelectorFromKey(key)
	        ))
	      )
	        state.loading = 5;
	      else {
	        href = assign(
	          { rel: "stylesheet", href: href, "data-precedence": precedence },
	          options
	        );
	        (options = preloadPropsMap.get(key)) &&
	          adoptPreloadPropsForStylesheet(href, options);
	        var link = (resource = ownerDocument.createElement("link"));
	        markNodeAsHoistable(link);
	        setInitialProperties(link, "link", href);
	        link._p = new Promise(function (resolve, reject) {
	          link.onload = resolve;
	          link.onerror = reject;
	        });
	        link.addEventListener("load", function () {
	          state.loading |= 1;
	        });
	        link.addEventListener("error", function () {
	          state.loading |= 2;
	        });
	        state.loading |= 4;
	        insertStylesheet(resource, precedence, ownerDocument);
	      }
	      resource = {
	        type: "stylesheet",
	        instance: resource,
	        count: 1,
	        state: state
	      };
	      styles.set(key, resource);
	    }
	  }
	}
	function preinitScript(src, options) {
	  previousDispatcher.X(src, options);
	  var ownerDocument = globalDocument;
	  if (ownerDocument && src) {
	    var scripts = getResourcesFromRoot(ownerDocument).hoistableScripts,
	      key = getScriptKey(src),
	      resource = scripts.get(key);
	    resource ||
	      ((resource = ownerDocument.querySelector(getScriptSelectorFromKey(key))),
	      resource ||
	        ((src = assign({ src: src, async: true }, options)),
	        (options = preloadPropsMap.get(key)) &&
	          adoptPreloadPropsForScript(src, options),
	        (resource = ownerDocument.createElement("script")),
	        markNodeAsHoistable(resource),
	        setInitialProperties(resource, "link", src),
	        ownerDocument.head.appendChild(resource)),
	      (resource = {
	        type: "script",
	        instance: resource,
	        count: 1,
	        state: null
	      }),
	      scripts.set(key, resource));
	  }
	}
	function preinitModuleScript(src, options) {
	  previousDispatcher.M(src, options);
	  var ownerDocument = globalDocument;
	  if (ownerDocument && src) {
	    var scripts = getResourcesFromRoot(ownerDocument).hoistableScripts,
	      key = getScriptKey(src),
	      resource = scripts.get(key);
	    resource ||
	      ((resource = ownerDocument.querySelector(getScriptSelectorFromKey(key))),
	      resource ||
	        ((src = assign({ src: src, async: true, type: "module" }, options)),
	        (options = preloadPropsMap.get(key)) &&
	          adoptPreloadPropsForScript(src, options),
	        (resource = ownerDocument.createElement("script")),
	        markNodeAsHoistable(resource),
	        setInitialProperties(resource, "link", src),
	        ownerDocument.head.appendChild(resource)),
	      (resource = {
	        type: "script",
	        instance: resource,
	        count: 1,
	        state: null
	      }),
	      scripts.set(key, resource));
	  }
	}
	function getResource(type, currentProps, pendingProps, currentResource) {
	  var JSCompiler_inline_result = (JSCompiler_inline_result =
	    rootInstanceStackCursor.current)
	    ? getHoistableRoot(JSCompiler_inline_result)
	    : null;
	  if (!JSCompiler_inline_result) throw Error(formatProdErrorMessage(446));
	  switch (type) {
	    case "meta":
	    case "title":
	      return null;
	    case "style":
	      return "string" === typeof pendingProps.precedence &&
	        "string" === typeof pendingProps.href
	        ? ((pendingProps = getStyleKey(pendingProps.href)),
	          (currentProps = getResourcesFromRoot(
	            JSCompiler_inline_result
	          ).hoistableStyles),
	          (currentResource = currentProps.get(pendingProps)),
	          currentResource ||
	            ((currentResource = {
	              type: "style",
	              instance: null,
	              count: 0,
	              state: null
	            }),
	            currentProps.set(pendingProps, currentResource)),
	          currentResource)
	        : { type: "void", instance: null, count: 0, state: null };
	    case "link":
	      if (
	        "stylesheet" === pendingProps.rel &&
	        "string" === typeof pendingProps.href &&
	        "string" === typeof pendingProps.precedence
	      ) {
	        type = getStyleKey(pendingProps.href);
	        var styles$268 = getResourcesFromRoot(
	            JSCompiler_inline_result
	          ).hoistableStyles,
	          resource$269 = styles$268.get(type);
	        resource$269 ||
	          ((JSCompiler_inline_result =
	            JSCompiler_inline_result.ownerDocument || JSCompiler_inline_result),
	          (resource$269 = {
	            type: "stylesheet",
	            instance: null,
	            count: 0,
	            state: { loading: 0, preload: null }
	          }),
	          styles$268.set(type, resource$269),
	          (styles$268 = JSCompiler_inline_result.querySelector(
	            getStylesheetSelectorFromKey(type)
	          ))
	            ? styles$268._p ||
	              ((resource$269.instance = styles$268),
	              (resource$269.state.loading = 5))
	            : ((styles$268 = preloadPropsMap.get(type)),
	              styles$268 ||
	                ((styles$268 = {
	                  rel: "preload",
	                  as: "style",
	                  href: pendingProps.href,
	                  crossOrigin: pendingProps.crossOrigin,
	                  integrity: pendingProps.integrity,
	                  media: pendingProps.media,
	                  hrefLang: pendingProps.hrefLang,
	                  referrerPolicy: pendingProps.referrerPolicy
	                }),
	                preloadPropsMap.set(type, styles$268)),
	              preloadStylesheet(
	                JSCompiler_inline_result,
	                type,
	                styles$268,
	                resource$269.state
	              )));
	        if (currentProps && null === currentResource)
	          throw Error(formatProdErrorMessage(528, ""));
	        return resource$269;
	      }
	      if (currentProps && null !== currentResource)
	        throw Error(formatProdErrorMessage(529, ""));
	      return null;
	    case "script":
	      return (
	        (currentProps = pendingProps.async),
	        (pendingProps = pendingProps.src),
	        "string" === typeof pendingProps &&
	        currentProps &&
	        "function" !== typeof currentProps &&
	        "symbol" !== typeof currentProps
	          ? ((pendingProps = getScriptKey(pendingProps)),
	            (currentProps = getResourcesFromRoot(
	              JSCompiler_inline_result
	            ).hoistableScripts),
	            (currentResource = currentProps.get(pendingProps)),
	            currentResource ||
	              ((currentResource = {
	                type: "script",
	                instance: null,
	                count: 0,
	                state: null
	              }),
	              currentProps.set(pendingProps, currentResource)),
	            currentResource)
	          : { type: "void", instance: null, count: 0, state: null }
	      );
	    default:
	      throw Error(formatProdErrorMessage(444, type));
	  }
	}
	function getStyleKey(href) {
	  return 'href="' + escapeSelectorAttributeValueInsideDoubleQuotes(href) + '"';
	}
	function getStylesheetSelectorFromKey(key) {
	  return 'link[rel="stylesheet"][' + key + "]";
	}
	function stylesheetPropsFromRawProps(rawProps) {
	  return assign({}, rawProps, {
	    "data-precedence": rawProps.precedence,
	    precedence: null
	  });
	}
	function preloadStylesheet(ownerDocument, key, preloadProps, state) {
	  if (
	    (key = ownerDocument.querySelector(
	      'link[rel="preload"][as="style"][' + key + "]"
	    ))
	  ) {
	    if (true !== key[internalLoadPendingKey]) {
	      state.loading = 1;
	      return;
	    }
	  } else
	    (key = ownerDocument.createElement("link")),
	      (key[internalLoadPendingKey] = true),
	      (key.onload = key.onerror = clearPendingLoadOnNode.bind(null, key)),
	      setInitialProperties(key, "link", preloadProps),
	      markNodeAsHoistable(key),
	      ownerDocument.head.appendChild(key);
	  state.preload = key;
	  key.addEventListener("load", function () {
	    return (state.loading |= 1);
	  });
	  key.addEventListener("error", function () {
	    return (state.loading |= 2);
	  });
	}
	function getScriptKey(src) {
	  return '[src="' + escapeSelectorAttributeValueInsideDoubleQuotes(src) + '"]';
	}
	function getScriptSelectorFromKey(key) {
	  return "script[async]" + key;
	}
	function acquireResource(hoistableRoot, resource, props) {
	  resource.count++;
	  if (null === resource.instance)
	    switch (resource.type) {
	      case "style":
	        var instance = hoistableRoot.querySelector(
	          'style[data-href~="' +
	            escapeSelectorAttributeValueInsideDoubleQuotes(props.href) +
	            '"]'
	        );
	        if (instance)
	          return (
	            (resource.instance = instance),
	            markNodeAsHoistable(instance),
	            instance
	          );
	        var styleProps = assign({}, props, {
	          "data-href": props.href,
	          "data-precedence": props.precedence,
	          href: null,
	          precedence: null
	        });
	        instance = (hoistableRoot.ownerDocument || hoistableRoot).createElement(
	          "style"
	        );
	        markNodeAsHoistable(instance);
	        setInitialProperties(instance, "style", styleProps);
	        insertStylesheet(instance, props.precedence, hoistableRoot);
	        return (resource.instance = instance);
	      case "stylesheet":
	        styleProps = getStyleKey(props.href);
	        var instance$274 = hoistableRoot.querySelector(
	          getStylesheetSelectorFromKey(styleProps)
	        );
	        if (instance$274)
	          return (
	            (resource.state.loading |= 4),
	            (resource.instance = instance$274),
	            markNodeAsHoistable(instance$274),
	            instance$274
	          );
	        instance = stylesheetPropsFromRawProps(props);
	        (styleProps = preloadPropsMap.get(styleProps)) &&
	          adoptPreloadPropsForStylesheet(instance, styleProps);
	        instance$274 = (
	          hoistableRoot.ownerDocument || hoistableRoot
	        ).createElement("link");
	        markNodeAsHoistable(instance$274);
	        var linkInstance = instance$274;
	        linkInstance._p = new Promise(function (resolve, reject) {
	          linkInstance.onload = resolve;
	          linkInstance.onerror = reject;
	        });
	        setInitialProperties(instance$274, "link", instance);
	        resource.state.loading |= 4;
	        insertStylesheet(instance$274, props.precedence, hoistableRoot);
	        return (resource.instance = instance$274);
	      case "script":
	        instance$274 = getScriptKey(props.src);
	        if (
	          (styleProps = hoistableRoot.querySelector(
	            getScriptSelectorFromKey(instance$274)
	          ))
	        )
	          return (
	            (resource.instance = styleProps),
	            markNodeAsHoistable(styleProps),
	            styleProps
	          );
	        instance = props;
	        if ((styleProps = preloadPropsMap.get(instance$274)))
	          (instance = assign({}, props)),
	            adoptPreloadPropsForScript(instance, styleProps);
	        hoistableRoot = hoistableRoot.ownerDocument || hoistableRoot;
	        styleProps = hoistableRoot.createElement("script");
	        markNodeAsHoistable(styleProps);
	        setInitialProperties(styleProps, "link", instance);
	        hoistableRoot.head.appendChild(styleProps);
	        return (resource.instance = styleProps);
	      case "void":
	        return null;
	      default:
	        throw Error(formatProdErrorMessage(443, resource.type));
	    }
	  else
	    "stylesheet" === resource.type &&
	      0 === (resource.state.loading & 4) &&
	      ((instance = resource.instance),
	      (resource.state.loading |= 4),
	      insertStylesheet(instance, props.precedence, hoistableRoot));
	  return resource.instance;
	}
	function insertStylesheet(instance, precedence, root) {
	  for (
	    var nodes = root.querySelectorAll(
	        'link[rel="stylesheet"][data-precedence],style[data-precedence]'
	      ),
	      last = nodes.length ? nodes[nodes.length - 1] : null,
	      prior = last,
	      i = 0;
	    i < nodes.length;
	    i++
	  ) {
	    var node = nodes[i];
	    if (node.dataset.precedence === precedence) prior = node;
	    else if (prior !== last) break;
	  }
	  prior
	    ? prior.parentNode.insertBefore(instance, prior.nextSibling)
	    : ((precedence = 9 === root.nodeType ? root.head : root),
	      precedence.insertBefore(instance, precedence.firstChild));
	}
	function adoptPreloadPropsForStylesheet(stylesheetProps, preloadProps) {
	  null == stylesheetProps.crossOrigin &&
	    (stylesheetProps.crossOrigin = preloadProps.crossOrigin);
	  null == stylesheetProps.referrerPolicy &&
	    (stylesheetProps.referrerPolicy = preloadProps.referrerPolicy);
	  null == stylesheetProps.title && (stylesheetProps.title = preloadProps.title);
	}
	function adoptPreloadPropsForScript(scriptProps, preloadProps) {
	  null == scriptProps.crossOrigin &&
	    (scriptProps.crossOrigin = preloadProps.crossOrigin);
	  null == scriptProps.referrerPolicy &&
	    (scriptProps.referrerPolicy = preloadProps.referrerPolicy);
	  null == scriptProps.integrity &&
	    (scriptProps.integrity = preloadProps.integrity);
	}
	var tagCaches = null;
	function getHydratableHoistableCache(type, keyAttribute, ownerDocument) {
	  if (null === tagCaches) {
	    var cache = new Map();
	    var caches = (tagCaches = new Map());
	    caches.set(ownerDocument, cache);
	  } else
	    (caches = tagCaches),
	      (cache = caches.get(ownerDocument)),
	      cache || ((cache = new Map()), caches.set(ownerDocument, cache));
	  if (cache.has(type)) return cache;
	  cache.set(type, null);
	  ownerDocument = ownerDocument.getElementsByTagName(type);
	  for (caches = 0; caches < ownerDocument.length; caches++) {
	    var node = ownerDocument[caches];
	    if (
	      !(
	        node[internalHoistableMarker] ||
	        node[internalInstanceKey] ||
	        ("link" === type && "stylesheet" === node.getAttribute("rel"))
	      ) &&
	      "http://www.w3.org/2000/svg" !== node.namespaceURI
	    ) {
	      var nodeKey = node.getAttribute(keyAttribute) || "";
	      nodeKey = type + nodeKey;
	      var existing = cache.get(nodeKey);
	      existing ? existing.push(node) : cache.set(nodeKey, [node]);
	    }
	  }
	  return cache;
	}
	function mountHoistable(hoistableRoot, type, instance) {
	  hoistableRoot = hoistableRoot.ownerDocument || hoistableRoot;
	  hoistableRoot.head.insertBefore(
	    instance,
	    "title" === type ? hoistableRoot.querySelector("head > title") : null
	  );
	}
	function isHostHoistableType(type, props, hostContext) {
	  if (1 === hostContext || null != props.itemProp) return false;
	  switch (type) {
	    case "meta":
	    case "title":
	      return true;
	    case "style":
	      if (
	        "string" !== typeof props.precedence ||
	        "string" !== typeof props.href ||
	        "" === props.href
	      )
	        break;
	      return true;
	    case "link":
	      if (
	        "string" !== typeof props.rel ||
	        "string" !== typeof props.href ||
	        "" === props.href ||
	        props.onLoad ||
	        props.onError
	      )
	        break;
	      switch (props.rel) {
	        case "stylesheet":
	          return (
	            (type = props.disabled),
	            "string" === typeof props.precedence && null == type
	          );
	        default:
	          return true;
	      }
	    case "script":
	      if (
	        props.async &&
	        "function" !== typeof props.async &&
	        "symbol" !== typeof props.async &&
	        !props.onLoad &&
	        !props.onError &&
	        props.src &&
	        "string" === typeof props.src
	      )
	        return true;
	  }
	  return false;
	}
	function maySuspendCommit(type, props) {
	  return (
	    "img" === type &&
	    null != props.src &&
	    "" !== props.src &&
	    null == props.onLoad &&
	    "lazy" !== props.loading
	  );
	}
	function preloadResource(resource) {
	  return "stylesheet" === resource.type && 0 === (resource.state.loading & 3)
	    ? false
	    : true;
	}
	function estimateImageBytes(instance) {
	  return (
	    (instance.width || 100) *
	    (instance.height || 100) *
	    ("number" === typeof devicePixelRatio ? devicePixelRatio : 1) *
	    0.25
	  );
	}
	function suspendInstance(state, instance) {
	  "function" === typeof instance.decode &&
	    (state.imgCount++,
	    instance.complete ||
	      ((state.imgBytes += estimateImageBytes(instance)),
	      state.suspenseyImages.push(instance)),
	    (state = onUnsuspendImg.bind(state)),
	    instance.decode().then(state, state));
	}
	function suspendResource(state, hoistableRoot, resource, props) {
	  if (
	    "stylesheet" === resource.type &&
	    ("string" !== typeof props.media ||
	      false !== matchMedia(props.media).matches) &&
	    0 === (resource.state.loading & 4)
	  ) {
	    if (null === resource.instance) {
	      var key = getStyleKey(props.href),
	        instance = hoistableRoot.querySelector(
	          getStylesheetSelectorFromKey(key)
	        );
	      if (instance) {
	        hoistableRoot = instance._p;
	        null !== hoistableRoot &&
	          "object" === typeof hoistableRoot &&
	          "function" === typeof hoistableRoot.then &&
	          (state.count++,
	          (state = onUnsuspend.bind(state)),
	          hoistableRoot.then(state, state));
	        resource.state.loading |= 4;
	        resource.instance = instance;
	        markNodeAsHoistable(instance);
	        return;
	      }
	      instance = hoistableRoot.ownerDocument || hoistableRoot;
	      props = stylesheetPropsFromRawProps(props);
	      (key = preloadPropsMap.get(key)) &&
	        adoptPreloadPropsForStylesheet(props, key);
	      instance = instance.createElement("link");
	      markNodeAsHoistable(instance);
	      var linkInstance = instance;
	      linkInstance._p = new Promise(function (resolve, reject) {
	        linkInstance.onload = resolve;
	        linkInstance.onerror = reject;
	      });
	      setInitialProperties(instance, "link", props);
	      resource.instance = instance;
	    }
	    null === state.stylesheets && (state.stylesheets = new Map());
	    state.stylesheets.set(resource, hoistableRoot);
	    (hoistableRoot = resource.state.preload) &&
	      0 === (resource.state.loading & 3) &&
	      (state.count++,
	      (resource = onUnsuspend.bind(state)),
	      hoistableRoot.addEventListener("load", resource),
	      hoistableRoot.addEventListener("error", resource));
	  }
	}
	var estimatedBytesWithinLimit = 0;
	function waitForCommitToBeReady(state, timeoutOffset) {
	  state.stylesheets &&
	    0 === state.count &&
	    insertSuspendedStylesheets(state, state.stylesheets);
	  return 0 < state.count || 0 < state.imgCount
	    ? function (commit) {
	        var stylesheetTimer = setTimeout(function () {
	          state.stylesheets &&
	            insertSuspendedStylesheets(state, state.stylesheets);
	          if (state.unsuspend) {
	            var unsuspend = state.unsuspend;
	            state.unsuspend = null;
	            unsuspend();
	          }
	        }, 6e4 + timeoutOffset);
	        0 < state.imgBytes &&
	          0 === estimatedBytesWithinLimit &&
	          (estimatedBytesWithinLimit = 62500 * estimateBandwidth());
	        var imgTimer = setTimeout(
	          function () {
	            state.waitingForImages = false;
	            if (
	              0 === state.count &&
	              (state.stylesheets &&
	                insertSuspendedStylesheets(state, state.stylesheets),
	              state.unsuspend)
	            ) {
	              var unsuspend = state.unsuspend;
	              state.unsuspend = null;
	              unsuspend();
	            }
	          },
	          (state.imgBytes > estimatedBytesWithinLimit ? 50 : 800) +
	            timeoutOffset
	        );
	        state.unsuspend = commit;
	        return function () {
	          state.unsuspend = null;
	          clearTimeout(stylesheetTimer);
	          clearTimeout(imgTimer);
	        };
	      }
	    : null;
	}
	function checkIfFullyUnsuspended(state) {
	  if (0 === state.count && (0 === state.imgCount || !state.waitingForImages))
	    if (state.stylesheets) insertSuspendedStylesheets(state, state.stylesheets);
	    else if (state.unsuspend) {
	      var unsuspend = state.unsuspend;
	      state.unsuspend = null;
	      unsuspend();
	    }
	}
	function onUnsuspend() {
	  this.count--;
	  checkIfFullyUnsuspended(this);
	}
	function onUnsuspendImg() {
	  this.imgCount--;
	  checkIfFullyUnsuspended(this);
	}
	var precedencesByRoot = null;
	function insertSuspendedStylesheets(state, resources) {
	  state.stylesheets = null;
	  null !== state.unsuspend &&
	    (state.count++,
	    (precedencesByRoot = new Map()),
	    resources.forEach(insertStylesheetIntoRoot, state),
	    (precedencesByRoot = null),
	    onUnsuspend.call(state));
	}
	function insertStylesheetIntoRoot(root, resource) {
	  if (!(resource.state.loading & 4)) {
	    var precedences = precedencesByRoot.get(root);
	    if (precedences) var last = precedences.get(null);
	    else {
	      precedences = new Map();
	      precedencesByRoot.set(root, precedences);
	      for (
	        var nodes = root.querySelectorAll(
	            "link[data-precedence],style[data-precedence]"
	          ),
	          i = 0;
	        i < nodes.length;
	        i++
	      ) {
	        var node = nodes[i];
	        if (
	          "LINK" === node.nodeName ||
	          "not all" !== node.getAttribute("media")
	        )
	          precedences.set(node.dataset.precedence, node), (last = node);
	      }
	      last && precedences.set(null, last);
	    }
	    nodes = resource.instance;
	    node = nodes.getAttribute("data-precedence");
	    i = precedences.get(node) || last;
	    i === last && precedences.set(null, nodes);
	    precedences.set(node, nodes);
	    this.count++;
	    last = onUnsuspend.bind(this);
	    nodes.addEventListener("load", last);
	    nodes.addEventListener("error", last);
	    i
	      ? i.parentNode.insertBefore(nodes, i.nextSibling)
	      : ((root = 9 === root.nodeType ? root.head : root),
	        root.insertBefore(nodes, root.firstChild));
	    resource.state.loading |= 4;
	  }
	}
	var HostTransitionContext = {
	  $$typeof: REACT_CONTEXT_TYPE,
	  Provider: null,
	  Consumer: null,
	  _currentValue: sharedNotPendingObject,
	  _currentValue2: sharedNotPendingObject,
	  _threadCount: 0
	};
	function FiberRootNode(
	  containerInfo,
	  tag,
	  hydrate,
	  identifierPrefix,
	  onUncaughtError,
	  onCaughtError,
	  onRecoverableError,
	  onDefaultTransitionIndicator,
	  formState
	) {
	  this.tag = 1;
	  this.containerInfo = containerInfo;
	  this.pingCache = this.current = this.pendingChildren = null;
	  this.timeoutHandle = -1;
	  this.callbackNode =
	    this.next =
	    this.pendingContext =
	    this.context =
	    this.cancelPendingCommit =
	      null;
	  this.callbackPriority = 0;
	  this.expirationTimes = createLaneMap(-1);
	  this.entangledLanes =
	    this.shellSuspendCounter =
	    this.errorRecoveryDisabledLanes =
	    this.expiredLanes =
	    this.warmLanes =
	    this.pingedLanes =
	    this.suspendedLanes =
	    this.pendingLanes =
	      0;
	  this.entanglements = createLaneMap(0);
	  this.hiddenUpdates = createLaneMap(null);
	  this.identifierPrefix = identifierPrefix;
	  this.onUncaughtError = onUncaughtError;
	  this.onCaughtError = onCaughtError;
	  this.onRecoverableError = onRecoverableError;
	  this.pooledCache = null;
	  this.pooledCacheLanes = 0;
	  this.formState = formState;
	  this.transitionTypes = null;
	  this.incompleteTransitions = new Map();
	}
	function createFiberRoot(
	  containerInfo,
	  tag,
	  hydrate,
	  initialChildren,
	  hydrationCallbacks,
	  isStrictMode,
	  identifierPrefix,
	  formState,
	  onUncaughtError,
	  onCaughtError,
	  onRecoverableError,
	  onDefaultTransitionIndicator
	) {
	  containerInfo = new FiberRootNode(
	    containerInfo,
	    tag,
	    hydrate,
	    identifierPrefix,
	    onUncaughtError,
	    onCaughtError,
	    onRecoverableError,
	    onDefaultTransitionIndicator,
	    formState
	  );
	  tag = 1;
	  true === isStrictMode && (tag |= 24);
	  isStrictMode = createFiberImplClass(3, null, null, tag);
	  containerInfo.current = isStrictMode;
	  isStrictMode.stateNode = containerInfo;
	  tag = createCache();
	  tag.refCount++;
	  containerInfo.pooledCache = tag;
	  tag.refCount++;
	  isStrictMode.memoizedState = {
	    element: initialChildren,
	    isDehydrated: hydrate,
	    cache: tag
	  };
	  initializeUpdateQueue(isStrictMode);
	  return containerInfo;
	}
	function getContextForSubtree(parentComponent) {
	  if (!parentComponent) return emptyContextObject;
	  parentComponent = emptyContextObject;
	  return parentComponent;
	}
	function updateContainerImpl(
	  rootFiber,
	  lane,
	  element,
	  container,
	  parentComponent,
	  callback
	) {
	  parentComponent = getContextForSubtree(parentComponent);
	  null === container.context
	    ? (container.context = parentComponent)
	    : (container.pendingContext = parentComponent);
	  container = createUpdate(lane);
	  container.payload = { element: element };
	  callback = void 0 === callback ? null : callback;
	  null !== callback && (container.callback = callback);
	  element = enqueueUpdate(rootFiber, container, lane);
	  null !== element &&
	    (scheduleUpdateOnFiber(element, rootFiber, lane),
	    entangleTransitions(element, rootFiber, lane));
	}
	function markRetryLaneImpl(fiber, retryLane) {
	  fiber = fiber.memoizedState;
	  if (null !== fiber && null !== fiber.dehydrated) {
	    var a = fiber.retryLane;
	    fiber.retryLane = 0 !== a && a < retryLane ? a : retryLane;
	  }
	}
	function markRetryLaneIfNotHydrated(fiber, retryLane) {
	  markRetryLaneImpl(fiber, retryLane);
	  (fiber = fiber.alternate) && markRetryLaneImpl(fiber, retryLane);
	}
	function attemptContinuousHydration(fiber) {
	  if (13 === fiber.tag || 31 === fiber.tag) {
	    var root = enqueueConcurrentRenderForLane(fiber, 67108864);
	    null !== root && scheduleUpdateOnFiber(root, fiber, 67108864);
	    markRetryLaneIfNotHydrated(fiber, 67108864);
	  }
	}
	function attemptHydrationAtCurrentPriority(fiber) {
	  if (13 === fiber.tag || 31 === fiber.tag) {
	    var lane = requestUpdateLane();
	    lane = getBumpedLaneForHydrationByLane(lane);
	    var root = enqueueConcurrentRenderForLane(fiber, lane);
	    null !== root && scheduleUpdateOnFiber(root, fiber, lane);
	    markRetryLaneIfNotHydrated(fiber, lane);
	  }
	}
	var _enabled = true;
	function dispatchDiscreteEvent(
	  domEventName,
	  eventSystemFlags,
	  container,
	  nativeEvent
	) {
	  var prevTransition = ReactSharedInternals.T;
	  ReactSharedInternals.T = null;
	  var previousPriority = ReactDOMSharedInternals.p;
	  try {
	    (ReactDOMSharedInternals.p = 2),
	      dispatchEvent(domEventName, eventSystemFlags, container, nativeEvent);
	  } finally {
	    (ReactDOMSharedInternals.p = previousPriority),
	      (ReactSharedInternals.T = prevTransition);
	  }
	}
	function dispatchContinuousEvent(
	  domEventName,
	  eventSystemFlags,
	  container,
	  nativeEvent
	) {
	  var prevTransition = ReactSharedInternals.T;
	  ReactSharedInternals.T = null;
	  var previousPriority = ReactDOMSharedInternals.p;
	  try {
	    (ReactDOMSharedInternals.p = 8),
	      dispatchEvent(domEventName, eventSystemFlags, container, nativeEvent);
	  } finally {
	    (ReactDOMSharedInternals.p = previousPriority),
	      (ReactSharedInternals.T = prevTransition);
	  }
	}
	function dispatchEvent(
	  domEventName,
	  eventSystemFlags,
	  targetContainer,
	  nativeEvent
	) {
	  if (_enabled) {
	    var blockedOn = findInstanceBlockingEvent(nativeEvent);
	    if (null === blockedOn)
	      dispatchEventForPluginEventSystem(
	        domEventName,
	        eventSystemFlags,
	        nativeEvent,
	        return_targetInst,
	        targetContainer
	      ),
	        clearIfContinuousEvent(domEventName, nativeEvent);
	    else if (
	      queueIfContinuousEvent(
	        blockedOn,
	        domEventName,
	        eventSystemFlags,
	        targetContainer,
	        nativeEvent
	      )
	    )
	      nativeEvent.stopPropagation();
	    else if (
	      (clearIfContinuousEvent(domEventName, nativeEvent),
	      eventSystemFlags & 4 &&
	        -1 < discreteReplayableEvents.indexOf(domEventName))
	    ) {
	      for (; null !== blockedOn; ) {
	        var fiber = getInstanceFromNode(blockedOn);
	        if (null !== fiber)
	          switch (fiber.tag) {
	            case 3:
	              fiber = fiber.stateNode;
	              if (fiber.current.memoizedState.isDehydrated) {
	                var lanes = getHighestPriorityLanes(fiber.pendingLanes);
	                if (0 !== lanes) {
	                  var root = fiber;
	                  root.pendingLanes |= 2;
	                  for (root.entangledLanes |= 2; lanes; ) {
	                    var lane = 1 << (31 - clz32(lanes));
	                    root.entanglements[1] |= lane;
	                    lanes &= ~lane;
	                  }
	                  ensureRootIsScheduled(fiber);
	                  0 === (executionContext & 6) &&
	                    ((workInProgressRootRenderTargetTime = now() + 500),
	                    flushSyncWorkAcrossRoots_impl(0));
	                }
	              }
	              break;
	            case 31:
	            case 13:
	              (root = enqueueConcurrentRenderForLane(fiber, 2)),
	                null !== root && scheduleUpdateOnFiber(root, fiber, 2),
	                flushSyncWork$1(),
	                markRetryLaneIfNotHydrated(fiber, 2);
	          }
	        fiber = findInstanceBlockingEvent(nativeEvent);
	        null === fiber &&
	          dispatchEventForPluginEventSystem(
	            domEventName,
	            eventSystemFlags,
	            nativeEvent,
	            return_targetInst,
	            targetContainer
	          );
	        if (fiber === blockedOn) break;
	        blockedOn = fiber;
	      }
	      null !== blockedOn && nativeEvent.stopPropagation();
	    } else
	      dispatchEventForPluginEventSystem(
	        domEventName,
	        eventSystemFlags,
	        nativeEvent,
	        null,
	        targetContainer
	      );
	  }
	}
	function findInstanceBlockingEvent(nativeEvent) {
	  nativeEvent = getEventTarget(nativeEvent);
	  return findInstanceBlockingTarget(nativeEvent);
	}
	var return_targetInst = null;
	function findInstanceBlockingTarget(targetNode) {
	  return_targetInst = null;
	  targetNode = getClosestInstanceFromNode(targetNode);
	  if (null !== targetNode) {
	    var nearestMounted = getNearestMountedFiber(targetNode);
	    if (null === nearestMounted) targetNode = null;
	    else {
	      var tag = nearestMounted.tag;
	      if (13 === tag) {
	        targetNode = getSuspenseInstanceFromFiber(nearestMounted);
	        if (null !== targetNode) return targetNode;
	        targetNode = null;
	      } else if (31 === tag) {
	        targetNode = getActivityInstanceFromFiber(nearestMounted);
	        if (null !== targetNode) return targetNode;
	        targetNode = null;
	      } else if (3 === tag) {
	        if (nearestMounted.stateNode.current.memoizedState.isDehydrated)
	          return 3 === nearestMounted.tag
	            ? nearestMounted.stateNode.containerInfo
	            : null;
	        targetNode = null;
	      } else nearestMounted !== targetNode && (targetNode = null);
	    }
	  }
	  return_targetInst = targetNode;
	  return null;
	}
	function getEventPriority(domEventName) {
	  switch (domEventName) {
	    case "beforetoggle":
	    case "cancel":
	    case "click":
	    case "close":
	    case "contextmenu":
	    case "copy":
	    case "cut":
	    case "auxclick":
	    case "dblclick":
	    case "dragend":
	    case "dragstart":
	    case "drop":
	    case "focusin":
	    case "focusout":
	    case "input":
	    case "invalid":
	    case "keydown":
	    case "keypress":
	    case "keyup":
	    case "mousedown":
	    case "mouseup":
	    case "paste":
	    case "pause":
	    case "play":
	    case "pointercancel":
	    case "pointerdown":
	    case "pointerup":
	    case "ratechange":
	    case "reset":
	    case "seeked":
	    case "submit":
	    case "toggle":
	    case "touchcancel":
	    case "touchend":
	    case "touchstart":
	    case "volumechange":
	    case "change":
	    case "selectionchange":
	    case "textInput":
	    case "compositionstart":
	    case "compositionend":
	    case "compositionupdate":
	    case "beforeblur":
	    case "afterblur":
	    case "beforeinput":
	    case "blur":
	    case "fullscreenchange":
	    case "fullscreenerror":
	    case "focus":
	    case "hashchange":
	    case "popstate":
	    case "select":
	    case "selectstart":
	      return 2;
	    case "drag":
	    case "dragenter":
	    case "dragexit":
	    case "dragleave":
	    case "dragover":
	    case "mousemove":
	    case "mouseout":
	    case "mouseover":
	    case "pointermove":
	    case "pointerout":
	    case "pointerover":
	    case "resize":
	    case "scroll":
	    case "touchmove":
	    case "wheel":
	    case "mouseenter":
	    case "mouseleave":
	    case "pointerenter":
	    case "pointerleave":
	      return 8;
	    case "message":
	      switch (getCurrentPriorityLevel()) {
	        case ImmediatePriority:
	          return 2;
	        case UserBlockingPriority:
	          return 8;
	        case NormalPriority$1:
	        case LowPriority:
	          return 32;
	        case IdlePriority:
	          return 268435456;
	        default:
	          return 32;
	      }
	    default:
	      return 32;
	  }
	}
	var hasScheduledReplayAttempt = false,
	  queuedFocus = null,
	  queuedDrag = null,
	  queuedMouse = null,
	  queuedPointers = new Map(),
	  queuedPointerCaptures = new Map(),
	  queuedExplicitHydrationTargets = [],
	  discreteReplayableEvents =
	    "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset".split(
	      " "
	    );
	function clearIfContinuousEvent(domEventName, nativeEvent) {
	  switch (domEventName) {
	    case "focusin":
	    case "focusout":
	      queuedFocus = null;
	      break;
	    case "dragenter":
	    case "dragleave":
	      queuedDrag = null;
	      break;
	    case "mouseover":
	    case "mouseout":
	      queuedMouse = null;
	      break;
	    case "pointerover":
	    case "pointerout":
	      queuedPointers.delete(nativeEvent.pointerId);
	      break;
	    case "gotpointercapture":
	    case "lostpointercapture":
	      queuedPointerCaptures.delete(nativeEvent.pointerId);
	  }
	}
	function accumulateOrCreateContinuousQueuedReplayableEvent(
	  existingQueuedEvent,
	  blockedOn,
	  domEventName,
	  eventSystemFlags,
	  targetContainer,
	  nativeEvent
	) {
	  if (
	    null === existingQueuedEvent ||
	    existingQueuedEvent.nativeEvent !== nativeEvent
	  )
	    return (
	      (existingQueuedEvent = {
	        blockedOn: blockedOn,
	        domEventName: domEventName,
	        eventSystemFlags: eventSystemFlags,
	        nativeEvent: nativeEvent,
	        targetContainers: [targetContainer]
	      }),
	      null !== blockedOn &&
	        ((blockedOn = getInstanceFromNode(blockedOn)),
	        null !== blockedOn && attemptContinuousHydration(blockedOn)),
	      existingQueuedEvent
	    );
	  existingQueuedEvent.eventSystemFlags |= eventSystemFlags;
	  blockedOn = existingQueuedEvent.targetContainers;
	  null !== targetContainer &&
	    -1 === blockedOn.indexOf(targetContainer) &&
	    blockedOn.push(targetContainer);
	  return existingQueuedEvent;
	}
	function queueIfContinuousEvent(
	  blockedOn,
	  domEventName,
	  eventSystemFlags,
	  targetContainer,
	  nativeEvent
	) {
	  switch (domEventName) {
	    case "focusin":
	      return (
	        (queuedFocus = accumulateOrCreateContinuousQueuedReplayableEvent(
	          queuedFocus,
	          blockedOn,
	          domEventName,
	          eventSystemFlags,
	          targetContainer,
	          nativeEvent
	        )),
	        true
	      );
	    case "dragenter":
	      return (
	        (queuedDrag = accumulateOrCreateContinuousQueuedReplayableEvent(
	          queuedDrag,
	          blockedOn,
	          domEventName,
	          eventSystemFlags,
	          targetContainer,
	          nativeEvent
	        )),
	        true
	      );
	    case "mouseover":
	      return (
	        (queuedMouse = accumulateOrCreateContinuousQueuedReplayableEvent(
	          queuedMouse,
	          blockedOn,
	          domEventName,
	          eventSystemFlags,
	          targetContainer,
	          nativeEvent
	        )),
	        true
	      );
	    case "pointerover":
	      var pointerId = nativeEvent.pointerId;
	      queuedPointers.set(
	        pointerId,
	        accumulateOrCreateContinuousQueuedReplayableEvent(
	          queuedPointers.get(pointerId) || null,
	          blockedOn,
	          domEventName,
	          eventSystemFlags,
	          targetContainer,
	          nativeEvent
	        )
	      );
	      return true;
	    case "gotpointercapture":
	      return (
	        (pointerId = nativeEvent.pointerId),
	        queuedPointerCaptures.set(
	          pointerId,
	          accumulateOrCreateContinuousQueuedReplayableEvent(
	            queuedPointerCaptures.get(pointerId) || null,
	            blockedOn,
	            domEventName,
	            eventSystemFlags,
	            targetContainer,
	            nativeEvent
	          )
	        ),
	        true
	      );
	  }
	  return false;
	}
	function attemptExplicitHydrationTarget(queuedTarget) {
	  var targetInst = getClosestInstanceFromNode(queuedTarget.target);
	  if (null !== targetInst) {
	    var nearestMounted = getNearestMountedFiber(targetInst);
	    if (null !== nearestMounted)
	      if (((targetInst = nearestMounted.tag), 13 === targetInst)) {
	        if (
	          ((targetInst = getSuspenseInstanceFromFiber(nearestMounted)),
	          null !== targetInst)
	        ) {
	          queuedTarget.blockedOn = targetInst;
	          runWithPriority(queuedTarget.priority, function () {
	            attemptHydrationAtCurrentPriority(nearestMounted);
	          });
	          return;
	        }
	      } else if (31 === targetInst) {
	        if (
	          ((targetInst = getActivityInstanceFromFiber(nearestMounted)),
	          null !== targetInst)
	        ) {
	          queuedTarget.blockedOn = targetInst;
	          runWithPriority(queuedTarget.priority, function () {
	            attemptHydrationAtCurrentPriority(nearestMounted);
	          });
	          return;
	        }
	      } else if (
	        3 === targetInst &&
	        nearestMounted.stateNode.current.memoizedState.isDehydrated
	      ) {
	        queuedTarget.blockedOn =
	          3 === nearestMounted.tag
	            ? nearestMounted.stateNode.containerInfo
	            : null;
	        return;
	      }
	  }
	  queuedTarget.blockedOn = null;
	}
	function attemptReplayContinuousQueuedEvent(queuedEvent) {
	  if (null !== queuedEvent.blockedOn) return false;
	  for (
	    var targetContainers = queuedEvent.targetContainers;
	    0 < targetContainers.length;

	  ) {
	    var nextBlockedOn = findInstanceBlockingEvent(queuedEvent.nativeEvent);
	    if (null === nextBlockedOn) {
	      nextBlockedOn = queuedEvent.nativeEvent;
	      var nativeEventClone = new nextBlockedOn.constructor(
	        nextBlockedOn.type,
	        nextBlockedOn
	      );
	      currentReplayingEvent = nativeEventClone;
	      nextBlockedOn.target.dispatchEvent(nativeEventClone);
	      currentReplayingEvent = null;
	    } else
	      return (
	        (targetContainers = getInstanceFromNode(nextBlockedOn)),
	        null !== targetContainers &&
	          attemptContinuousHydration(targetContainers),
	        (queuedEvent.blockedOn = nextBlockedOn),
	        false
	      );
	    targetContainers.shift();
	  }
	  return true;
	}
	function attemptReplayContinuousQueuedEventInMap(queuedEvent, key, map) {
	  attemptReplayContinuousQueuedEvent(queuedEvent) && map.delete(key);
	}
	function replayUnblockedEvents() {
	  hasScheduledReplayAttempt = false;
	  null !== queuedFocus &&
	    attemptReplayContinuousQueuedEvent(queuedFocus) &&
	    (queuedFocus = null);
	  null !== queuedDrag &&
	    attemptReplayContinuousQueuedEvent(queuedDrag) &&
	    (queuedDrag = null);
	  null !== queuedMouse &&
	    attemptReplayContinuousQueuedEvent(queuedMouse) &&
	    (queuedMouse = null);
	  queuedPointers.forEach(attemptReplayContinuousQueuedEventInMap);
	  queuedPointerCaptures.forEach(attemptReplayContinuousQueuedEventInMap);
	}
	function scheduleCallbackIfUnblocked(queuedEvent, unblocked) {
	  queuedEvent.blockedOn === unblocked &&
	    ((queuedEvent.blockedOn = null),
	    hasScheduledReplayAttempt ||
	      ((hasScheduledReplayAttempt = true),
	      Scheduler.unstable_scheduleCallback(
	        Scheduler.unstable_NormalPriority,
	        replayUnblockedEvents
	      )));
	}
	var lastScheduledReplayQueue = null;
	function scheduleReplayQueueIfNeeded(formReplayingQueue) {
	  lastScheduledReplayQueue !== formReplayingQueue &&
	    ((lastScheduledReplayQueue = formReplayingQueue),
	    Scheduler.unstable_scheduleCallback(
	      Scheduler.unstable_NormalPriority,
	      function () {
	        lastScheduledReplayQueue === formReplayingQueue &&
	          (lastScheduledReplayQueue = null);
	        for (var i = 0; i < formReplayingQueue.length; i += 3) {
	          var form = formReplayingQueue[i],
	            submitterOrAction = formReplayingQueue[i + 1],
	            formData = formReplayingQueue[i + 2];
	          if ("function" !== typeof submitterOrAction)
	            if (null === findInstanceBlockingTarget(submitterOrAction || form))
	              continue;
	            else break;
	          var formInst = getInstanceFromNode(form);
	          null !== formInst &&
	            (formReplayingQueue.splice(i, 3),
	            (i -= 3),
	            startHostTransition(
	              formInst,
	              {
	                pending: true,
	                data: formData,
	                method: form.method,
	                action: submitterOrAction
	              },
	              submitterOrAction,
	              formData
	            ));
	        }
	      }
	    ));
	}
	function retryIfBlockedOn(unblocked) {
	  function unblock(queuedEvent) {
	    return scheduleCallbackIfUnblocked(queuedEvent, unblocked);
	  }
	  null !== queuedFocus && scheduleCallbackIfUnblocked(queuedFocus, unblocked);
	  null !== queuedDrag && scheduleCallbackIfUnblocked(queuedDrag, unblocked);
	  null !== queuedMouse && scheduleCallbackIfUnblocked(queuedMouse, unblocked);
	  queuedPointers.forEach(unblock);
	  queuedPointerCaptures.forEach(unblock);
	  for (var i = 0; i < queuedExplicitHydrationTargets.length; i++) {
	    var queuedTarget = queuedExplicitHydrationTargets[i];
	    queuedTarget.blockedOn === unblocked && (queuedTarget.blockedOn = null);
	  }
	  for (
	    ;
	    0 < queuedExplicitHydrationTargets.length &&
	    ((i = queuedExplicitHydrationTargets[0]), null === i.blockedOn);

	  )
	    attemptExplicitHydrationTarget(i),
	      null === i.blockedOn && queuedExplicitHydrationTargets.shift();
	  i = (unblocked.ownerDocument || unblocked).$$reactFormReplay;
	  if (null != i)
	    for (queuedTarget = 0; queuedTarget < i.length; queuedTarget += 3) {
	      var form = i[queuedTarget],
	        submitterOrAction = i[queuedTarget + 1],
	        formProps = form[internalPropsKey] || null;
	      if ("function" === typeof submitterOrAction)
	        formProps || scheduleReplayQueueIfNeeded(i);
	      else if (formProps) {
	        var action = null;
	        if (submitterOrAction && submitterOrAction.hasAttribute("formAction"))
	          if (
	            ((form = submitterOrAction),
	            (formProps = submitterOrAction[internalPropsKey] || null))
	          )
	            action = formProps.formAction;
	          else {
	            if (null !== findInstanceBlockingTarget(form)) continue;
	          }
	        else action = formProps.action;
	        "function" === typeof action
	          ? (i[queuedTarget + 1] = action)
	          : (i.splice(queuedTarget, 3), (queuedTarget -= 3));
	        scheduleReplayQueueIfNeeded(i);
	      }
	    }
	}
	function defaultOnDefaultTransitionIndicator() {
	  function handleNavigate(event) {
	    event.canIntercept &&
	      "react-transition" === event.info &&
	      event.intercept({
	        handler: function () {
	          return new Promise(function (resolve) {
	            return (pendingResolve = resolve);
	          });
	        },
	        focusReset: "manual",
	        scroll: "manual"
	      });
	  }
	  function handleNavigateComplete() {
	    null !== pendingResolve && (pendingResolve(), (pendingResolve = null));
	    isCancelled || setTimeout(startFakeNavigation, 20);
	  }
	  function startFakeNavigation() {
	    if (!isCancelled && !navigation.transition) {
	      var currentEntry = navigation.currentEntry;
	      currentEntry &&
	        null != currentEntry.url &&
	        navigation.navigate(currentEntry.url, {
	          state: currentEntry.getState(),
	          info: "react-transition",
	          history: "replace"
	        });
	    }
	  }
	  if ("object" === typeof navigation) {
	    var isCancelled = false,
	      pendingResolve = null;
	    navigation.addEventListener("navigate", handleNavigate);
	    navigation.addEventListener("navigatesuccess", handleNavigateComplete);
	    navigation.addEventListener("navigateerror", handleNavigateComplete);
	    setTimeout(startFakeNavigation, 100);
	    return function () {
	      isCancelled = true;
	      navigation.removeEventListener("navigate", handleNavigate);
	      navigation.removeEventListener("navigatesuccess", handleNavigateComplete);
	      navigation.removeEventListener("navigateerror", handleNavigateComplete);
	      null !== pendingResolve && (pendingResolve(), (pendingResolve = null));
	    };
	  }
	}
	function ReactDOMRoot(internalRoot) {
	  this._internalRoot = internalRoot;
	}
	ReactDOMHydrationRoot.prototype.render = ReactDOMRoot.prototype.render =
	  function (children) {
	    var root = this._internalRoot;
	    if (null === root) throw Error(formatProdErrorMessage(409));
	    var current = root.current,
	      lane = requestUpdateLane();
	    updateContainerImpl(current, lane, children, root, null, null);
	  };
	ReactDOMHydrationRoot.prototype.unmount = ReactDOMRoot.prototype.unmount =
	  function () {
	    var root = this._internalRoot;
	    if (null !== root) {
	      this._internalRoot = null;
	      var container = root.containerInfo;
	      updateContainerImpl(root.current, 2, null, root, null, null);
	      flushSyncWork$1();
	      container[internalContainerInstanceKey] = null;
	    }
	  };
	function ReactDOMHydrationRoot(internalRoot) {
	  this._internalRoot = internalRoot;
	}
	ReactDOMHydrationRoot.prototype.unstable_scheduleHydration = function (target) {
	  if (target) {
	    var updatePriority = resolveUpdatePriority();
	    target = { blockedOn: null, target: target, priority: updatePriority };
	    for (
	      var i = 0;
	      i < queuedExplicitHydrationTargets.length &&
	      0 !== updatePriority &&
	      updatePriority < queuedExplicitHydrationTargets[i].priority;
	      i++
	    );
	    queuedExplicitHydrationTargets.splice(i, 0, target);
	    0 === i && attemptExplicitHydrationTarget(target);
	  }
	};
	var isomorphicReactPackageVersion$jscomp$inline_2043 = React.version;
	if (
	  "19.3.1" !==
	  isomorphicReactPackageVersion$jscomp$inline_2043
	)
	  throw Error(
	    formatProdErrorMessage(
	      527,
	      isomorphicReactPackageVersion$jscomp$inline_2043,
	      "19.3.1"
	    )
	  );
	ReactDOMSharedInternals.findDOMNode = function (componentOrElement) {
	  var fiber = componentOrElement._reactInternals;
	  if (void 0 === fiber) {
	    if ("function" === typeof componentOrElement.render)
	      throw Error(formatProdErrorMessage(188));
	    componentOrElement = Object.keys(componentOrElement).join(",");
	    throw Error(formatProdErrorMessage(268, componentOrElement));
	  }
	  componentOrElement = findCurrentFiberUsingSlowPath(fiber);
	  componentOrElement =
	    null !== componentOrElement
	      ? findCurrentHostFiberImpl(componentOrElement)
	      : null;
	  componentOrElement =
	    null === componentOrElement ? null : componentOrElement.stateNode;
	  return componentOrElement;
	};
	var internals$jscomp$inline_2586 = {
	  bundleType: 0,
	  version: "19.3.1",
	  rendererPackageName: "react-dom",
	  currentDispatcherRef: ReactSharedInternals,
	  reconcilerVersion: "19.3.1"
	};
	if ("undefined" !== typeof __REACT_DEVTOOLS_GLOBAL_HOOK__) {
	  var hook$jscomp$inline_2587 = __REACT_DEVTOOLS_GLOBAL_HOOK__;
	  if (
	    !hook$jscomp$inline_2587.isDisabled &&
	    hook$jscomp$inline_2587.supportsFiber
	  )
	    try {
	      (rendererID = hook$jscomp$inline_2587.inject(
	        internals$jscomp$inline_2586
	      )),
	        (injectedHook = hook$jscomp$inline_2587);
	    } catch (err) {}
	}
	reactDomClient_production.createRoot = function (container, options) {
	  if (!isValidContainer(container)) throw Error(formatProdErrorMessage(299));
	  var isStrictMode = false,
	    identifierPrefix = "",
	    onUncaughtError = defaultOnUncaughtError,
	    onCaughtError = defaultOnCaughtError,
	    onRecoverableError = defaultOnRecoverableError;
	  null !== options &&
	    void 0 !== options &&
	    (true === options.unstable_strictMode && (isStrictMode = true),
	    void 0 !== options.identifierPrefix &&
	      (identifierPrefix = options.identifierPrefix),
	    void 0 !== options.onUncaughtError &&
	      (onUncaughtError = options.onUncaughtError),
	    void 0 !== options.onCaughtError && (onCaughtError = options.onCaughtError),
	    void 0 !== options.onRecoverableError &&
	      (onRecoverableError = options.onRecoverableError));
	  options = createFiberRoot(
	    container,
	    1,
	    false,
	    null,
	    null,
	    isStrictMode,
	    identifierPrefix,
	    null,
	    onUncaughtError,
	    onCaughtError,
	    onRecoverableError,
	    defaultOnDefaultTransitionIndicator
	  );
	  container[internalContainerInstanceKey] = options.current;
	  listenToAllSupportedEvents(container);
	  return new ReactDOMRoot(options);
	};
	reactDomClient_production.hydrateRoot = function (container, initialChildren, options) {
	  if (!isValidContainer(container)) throw Error(formatProdErrorMessage(299));
	  var isStrictMode = false,
	    identifierPrefix = "",
	    onUncaughtError = defaultOnUncaughtError,
	    onCaughtError = defaultOnCaughtError,
	    onRecoverableError = defaultOnRecoverableError,
	    formState = null;
	  null !== options &&
	    void 0 !== options &&
	    (true === options.unstable_strictMode && (isStrictMode = true),
	    void 0 !== options.identifierPrefix &&
	      (identifierPrefix = options.identifierPrefix),
	    void 0 !== options.onUncaughtError &&
	      (onUncaughtError = options.onUncaughtError),
	    void 0 !== options.onCaughtError && (onCaughtError = options.onCaughtError),
	    void 0 !== options.onRecoverableError &&
	      (onRecoverableError = options.onRecoverableError),
	    void 0 !== options.formState && (formState = options.formState));
	  initialChildren = createFiberRoot(
	    container,
	    1,
	    true,
	    initialChildren,
	    null != options ? options : null,
	    isStrictMode,
	    identifierPrefix,
	    formState,
	    onUncaughtError,
	    onCaughtError,
	    onRecoverableError,
	    defaultOnDefaultTransitionIndicator
	  );
	  initialChildren.context = getContextForSubtree(null);
	  options = initialChildren.current;
	  isStrictMode = requestUpdateLane();
	  isStrictMode = getBumpedLaneForHydrationByLane(isStrictMode);
	  identifierPrefix = createUpdate(isStrictMode);
	  identifierPrefix.callback = null;
	  enqueueUpdate(options, identifierPrefix, isStrictMode);
	  options = isStrictMode;
	  initialChildren.current.lanes = options;
	  markRootUpdated$1(initialChildren, options);
	  ensureRootIsScheduled(initialChildren);
	  container[internalContainerInstanceKey] = initialChildren.current;
	  listenToAllSupportedEvents(container);
	  return new ReactDOMHydrationRoot(initialChildren);
	};
	reactDomClient_production.version = "19.3.1";
	return reactDomClient_production;
}

var hasRequiredClient;

function requireClient () {
	if (hasRequiredClient) return client$1.exports;
	hasRequiredClient = 1;

	function checkDCE() {
	  /* global __REACT_DEVTOOLS_GLOBAL_HOOK__ */
	  if (
	    typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ === 'undefined' ||
	    typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE !== 'function'
	  ) {
	    return;
	  }
	  try {
	    // Verify that the code above has been dead code eliminated (DCE'd).
	    __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(checkDCE);
	  } catch (err) {
	    // DevTools shouldn't crash React, no matter what.
	    // We should still report in case we break this code.
	    console.error(err);
	  }
	}

	{
	  // DCE check should happen before ReactDOM bundle executes so that
	  // DevTools can report bad minification during injection.
	  checkDCE();
	  client$1.exports = requireReactDomClient_production();
	}
	return client$1.exports;
}

var clientExports = requireClient();

var reactExports = requireReact();

const CHECKS = {
    input: 'Controller input',
    trigger: 'Controller shortcut',
    wake: 'Wake from sleep',
    picture: 'TV picture',
    audio: 'TV audio',
};
const EMPTY_ANSWERS = {
    input: 'skip',
    trigger: 'skip',
    wake: 'skip',
    picture: 'skip',
    audio: 'skip',
};
const object = (value) => typeof value === 'object' && value !== null && !Array.isArray(value);
const text = (value, fallback = '') => typeof value === 'string' ? value : fallback;
const targetKey = (target) => !target
    ? ''
    : target.kind === 'usb'
        ? `usb:${target.port}:${target.id}`
        : `bluetooth:${target.adapter}:${target.address}`;
const targetLabel = (target) => target.kind === 'usb'
    ? `USB ${target.port} · ${target.id}`
    : `Bluetooth · ${target.adapter} · ${target.address}`;
const deviceName = (device) => device.name ||
    device.label ||
    device.product ||
    (device.target.kind === 'usb' ? 'USB connection' : 'Bluetooth controller');
function dateLabel(value) {
    if (!value)
        return 'Not checked yet';
    const date = new Date(value);
    return Number.isNaN(date.valueOf())
        ? 'Date unavailable'
        : date.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
}

const paths = {
    home: (jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: jsxRuntimeExports.jsx("path", { d: "m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z" }) })),
    controller: (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("path", { d: "M7 7h10c3 0 4 3 4 7s-2 5-4 2l-1-1H8l-1 1c-2 3-4 2-4-2s1-7 4-7Z" }), jsxRuntimeExports.jsx("path", { d: "M7 10v4m-2-2h4m6-1h.01m3 2h.01" })] })),
    settings: (jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: jsxRuntimeExports.jsx("path", { d: "M4 7h16M4 17h16M8 4v6m8 4v6" }) })),
    bluetooth: (jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: jsxRuntimeExports.jsx("path", { d: "m7 7 10 10-5 4V3l5 4L7 17" }) })),
    check: jsxRuntimeExports.jsx("path", { d: "m5 12 4 4L19 6" }),
    chevron: jsxRuntimeExports.jsx("path", { d: "m9 5 7 7-7 7" }),
    arrow: (jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: jsxRuntimeExports.jsx("path", { d: "M4 12h16m-6-6 6 6-6 6" }) })),
    back: (jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: jsxRuntimeExports.jsx("path", { d: "M20 12H4m6-6-6 6 6 6" }) })),
    refresh: (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("path", { d: "M20 7v5h-5M4 17v-5h5" }), jsxRuntimeExports.jsx("path", { d: "M6 6a8 8 0 0 1 13 2M5 16a8 8 0 0 0 13 2" })] })),
    history: (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("path", { d: "M3 4v5h5" }), jsxRuntimeExports.jsx("path", { d: "M4 8a9 9 0 1 1-1 7m9-9v6l4 2" })] })),
    help: (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("circle", { cx: "12", cy: "12", r: "9" }), jsxRuntimeExports.jsx("path", { d: "M9.5 8a2.5 2.5 0 1 1 4 2c-1 .7-1.5 1-1.5 3m0 3h.01" })] })),
    tv: (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("rect", { x: "3", y: "4", width: "18", height: "13", rx: "2" }), jsxRuntimeExports.jsx("path", { d: "M8 21h8m-4-4v4" })] })),
    power: (jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: jsxRuntimeExports.jsx("path", { d: "M12 2v9m-5-7a9 9 0 1 0 10 0" }) })),
    usb: (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("path", { d: "M12 21V3m-3 3 3-3 3 3M12 16l-5-4V8m5 5 5-4V6" }), jsxRuntimeExports.jsx("circle", { cx: "7", cy: "7", r: "1" }), jsxRuntimeExports.jsx("path", { d: "M16 4h2v2h-2z" })] })),
    shield: (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("path", { d: "m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6z" }), jsxRuntimeExports.jsx("path", { d: "m8 12 3 3 5-6" })] })),
    warning: (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("path", { d: "m12 3 10 18H2z" }), jsxRuntimeExports.jsx("path", { d: "M12 9v5m0 3h.01" })] })),
    download: (jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: jsxRuntimeExports.jsx("path", { d: "M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5" }) })),
    plus: jsxRuntimeExports.jsx("path", { d: "M12 5v14M5 12h14" }),
    close: jsxRuntimeExports.jsx("path", { d: "m6 6 12 12M18 6 6 18" }),
    steam: (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("circle", { cx: "16", cy: "8", r: "4" }), jsxRuntimeExports.jsx("circle", { cx: "7", cy: "17", r: "3" }), jsxRuntimeExports.jsx("path", { d: "m3 14 5 2 6-6m-4 7 6-5" })] })),
    search: (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("circle", { cx: "10", cy: "10", r: "6" }), jsxRuntimeExports.jsx("path", { d: "m15 15 6 6" })] })),
};
function Icon({ name, className = '' }) {
    return (jsxRuntimeExports.jsx("svg", { className: `icon ${className}`, width: "24", height: "24", viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "1.7", strokeLinecap: "round", strokeLinejoin: "round", "aria-hidden": "true", children: paths[name] || paths.controller }));
}
function Heading({ eyebrow, title, children, actions, }) {
    return (jsxRuntimeExports.jsxs("header", { className: "page-heading", children: [jsxRuntimeExports.jsxs("div", { children: [eyebrow && jsxRuntimeExports.jsx("p", { className: "eyebrow", children: eyebrow }), jsxRuntimeExports.jsx("h1", { tabIndex: -1, "data-page-heading": true, children: title }), children && jsxRuntimeExports.jsx("div", { className: "lede", children: children })] }), actions && jsxRuntimeExports.jsx("div", { className: "heading-actions", children: actions })] }));
}
function Notice({ tone = 'info', title, children, }) {
    return (jsxRuntimeExports.jsxs("div", { className: `notice ${tone}`, children: [jsxRuntimeExports.jsx(Icon, { name: tone === 'warning' ? 'warning' : tone === 'success' ? 'check' : 'help' }), jsxRuntimeExports.jsxs("div", { children: [title && jsxRuntimeExports.jsx("strong", { children: title }), jsxRuntimeExports.jsx("div", { children: children })] })] }));
}
function Empty({ icon = 'controller', title, children, }) {
    return (jsxRuntimeExports.jsxs("div", { className: "empty-state", children: [jsxRuntimeExports.jsx("div", { className: "empty-icon", children: jsxRuntimeExports.jsx(Icon, { name: icon }) }), jsxRuntimeExports.jsx("h3", { children: title }), jsxRuntimeExports.jsx("div", { children: children })] }));
}
function Loader({ label = 'Checking the local app…' }) {
    return (jsxRuntimeExports.jsxs("div", { className: "loading", role: "status", children: [jsxRuntimeExports.jsx("span", { className: "spinner" }), label] }));
}
function ModelImage({ model, colorway, className = '', }) {
    const finish = model?.colorways.find((item) => item.id === colorway);
    const source = finish?.image || model?.image;
    return (jsxRuntimeExports.jsx("div", { className: `model-image ${className}`, children: model && source && /^\/?assets\/controllers\/[a-z0-9-]+\.png$/.test(source) ? (jsxRuntimeExports.jsx("img", { src: '/' + source.replace(/^\//, ''), alt: finish?.image ? `${model.name} · ${finish.name}` : model.name, loading: "lazy", width: "220", height: "165" })) : (jsxRuntimeExports.jsx(Icon, { name: "controller" })) }));
}
const connectionNames = {
    auto: 'Use detected connection',
    receiver: '2.4 GHz receiver',
    adapter: '8BitDo USB Wireless Adapter',
    adapter2: '8BitDo USB Wireless Adapter 2',
    bluetooth: 'PC Bluetooth',
    wired: 'USB cable',
};
function VerifiedBadge({ model }) {
    return model?.verified ? (jsxRuntimeExports.jsxs("span", { className: "badge good verified-model", title: model.evidence, children: [jsxRuntimeExports.jsx(Icon, { name: "check" }), " ", jsxRuntimeExports.jsx("span", { children: "Verified" }), " \u00B7 2.4 GHz"] })) : null;
}
function ColorwayPicker({ model, value, onChange, }) {
    if (!model?.colorways.length)
        return null;
    return (jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsx("span", { children: "Colorway" }), jsxRuntimeExports.jsxs("select", { value: value, onChange: (event) => onChange(event.target.value), children: [jsxRuntimeExports.jsx("option", { value: "", children: "Not listed / not sure" }), model.colorways.map((item) => (jsxRuntimeExports.jsx("option", { value: item.id, children: item.name }, item.id)))] })] }));
}
function ColorPicker({ colors, value, onChange, }) {
    return (jsxRuntimeExports.jsxs("fieldset", { className: "color-picker", children: [jsxRuntimeExports.jsx("legend", { children: "Label color" }), jsxRuntimeExports.jsx("div", { children: Object.keys(colors).map((color) => (jsxRuntimeExports.jsxs("label", { className: `color-option color-${color}`, children: [jsxRuntimeExports.jsx("input", { type: "radio", name: "controller-color", value: color, checked: value === color, onChange: () => onChange(color) }), jsxRuntimeExports.jsx("span", { className: "swatch", children: jsxRuntimeExports.jsx(Icon, { name: "check" }) }), jsxRuntimeExports.jsx("span", { className: "sr-only", children: color })] }, color))) })] }));
}
function ProfileCard({ profile, model, onOpen, onEdit, }) {
    const finish = model?.colorways.find((item) => item.id === profile.colorway);
    const path = profile.connection_type || 'auto';
    const tested = model?.verified && (path === 'receiver' || path === 'auto') &&
        profile.binding?.kind !== 'bluetooth';
    return (jsxRuntimeExports.jsxs("article", { className: `profile-card color-${profile.color}`, children: [jsxRuntimeExports.jsxs("button", { className: "profile-main", onClick: onOpen, children: [jsxRuntimeExports.jsx(ModelImage, { model: model, colorway: profile.colorway }), jsxRuntimeExports.jsxs("span", { className: "profile-copy", children: [jsxRuntimeExports.jsxs("span", { className: "profile-tag", children: [jsxRuntimeExports.jsx("span", { className: "color-dot" }), profile.preferred_player
                                        ? `Preferred Player ${profile.preferred_player}`
                                        : 'Your controller'] }), jsxRuntimeExports.jsx("strong", { children: profile.nickname }), jsxRuntimeExports.jsxs("span", { className: "subtle", children: [model?.name.replace(/^8BitDo /, '') || 'Another controller', finish && ` · ${finish.name}`] }), tested && jsxRuntimeExports.jsx(VerifiedBadge, { model: model }), profile.wake_launch && jsxRuntimeExports.jsx("span", { className: "subtle", children: "Auto-launch on reconnect after sleep" })] }), jsxRuntimeExports.jsx(Icon, { name: "chevron" })] }), jsxRuntimeExports.jsxs("div", { className: "profile-bottom", children: [jsxRuntimeExports.jsx("span", { children: profile.binding && path !== 'auto'
                            ? connectionNames[path]
                            : profile.binding
                                ? profile.binding.kind === 'usb'
                                    ? 'USB connection linked'
                                    : 'Bluetooth linked'
                                : 'Choose a connection' }), jsxRuntimeExports.jsx("button", { className: "text-button", onClick: onEdit, "aria-label": `Edit ${profile.nickname}`, children: "Edit" })] })] }));
}
function Details({ title = 'Technical details', value, }) {
    return (jsxRuntimeExports.jsxs("details", { className: "details", children: [jsxRuntimeExports.jsx("summary", { children: title }), jsxRuntimeExports.jsx("pre", { children: typeof value === 'string' ? value : JSON.stringify(value, null, 2) })] }));
}
function ConfirmDialog({ request, onClose, }) {
    const dialog = reactExports.useRef(null), title = reactExports.useId(), description = reactExports.useId();
    const [busy, setBusy] = reactExports.useState(false);
    const [failure, setFailure] = reactExports.useState('');
    const [acknowledged, setAcknowledged] = reactExports.useState(false);
    reactExports.useEffect(() => {
        const active = document.activeElement;
        dialog.current?.showModal();
        return () => {
            dialog.current?.close();
            active?.focus();
        };
    }, []);
    return (jsxRuntimeExports.jsxs("dialog", { ref: dialog, className: "confirm-dialog", "aria-labelledby": title, "aria-describedby": description, onCancel: (event) => {
            event.preventDefault();
            if (!busy)
                onClose();
        }, children: [jsxRuntimeExports.jsx("div", { className: `dialog-icon ${request.danger ? 'warning' : ''}`, children: jsxRuntimeExports.jsx(Icon, { name: request.danger ? 'warning' : 'shield' }) }), jsxRuntimeExports.jsx("h2", { id: title, children: request.title }), jsxRuntimeExports.jsx("p", { id: description, children: request.description }), request.summary && jsxRuntimeExports.jsx("div", { className: "plan-summary", children: request.summary }), request.acknowledgment && (jsxRuntimeExports.jsxs("label", { className: "check-field", children: [jsxRuntimeExports.jsx("input", { type: "checkbox", checked: acknowledged, disabled: busy, onChange: (event) => setAcknowledged(event.target.checked) }), jsxRuntimeExports.jsx("span", { children: request.acknowledgment })] })), failure && (jsxRuntimeExports.jsx("p", { role: "alert", className: "danger-text", children: failure })), jsxRuntimeExports.jsxs("div", { className: "dialog-actions", children: [jsxRuntimeExports.jsx("button", { autoFocus: true, className: "button secondary", disabled: busy, onClick: onClose, children: "Cancel" }), jsxRuntimeExports.jsx("button", { className: `button ${request.danger ? 'danger' : 'primary'}`, disabled: busy || (!!request.acknowledgment && !acknowledged), onClick: async () => {
                            setBusy(true);
                            setFailure('');
                            try {
                                await request.onConfirm();
                                onClose();
                            }
                            catch (error) {
                                setFailure(error instanceof Error
                                    ? error.message
                                    : 'The action could not be completed. Check the current state before trying again.');
                            }
                            finally {
                                setBusy(false);
                            }
                        }, children: busy ? (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("span", { className: "spinner" }), "Working\u2026"] })) : (request.button) })] })] }));
}
function HistoryList({ items, }) {
    return (jsxRuntimeExports.jsx("div", { className: "history-list", children: items
            .slice()
            .reverse()
            .map((item) => (jsxRuntimeExports.jsxs("div", { className: "history-row", children: [jsxRuntimeExports.jsx("span", { className: `result-dot ${item.answer}` }), jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("strong", { children: {
                                input: 'Controller input',
                                trigger: 'Controller shortcut',
                                wake: 'Wake from sleep',
                                picture: 'TV picture',
                                audio: 'TV audio',
                            }[item.check] || item.check }), jsxRuntimeExports.jsx("span", { children: dateLabel(item.date) })] }), jsxRuntimeExports.jsx("span", { className: `badge ${item.answer === 'yes' ? 'good' : item.answer === 'no' ? 'warn' : ''}`, children: item.answer === 'yes'
                        ? 'Worked'
                        : item.answer === 'no'
                            ? 'Needs attention'
                            : 'Not tested' }), item.stale && jsxRuntimeExports.jsx("span", { className: "badge warn", children: "Recheck after changes" })] }, item.id))) }));
}
function SelectTarget({ profiles, target, onChange, }) {
    const key = targetKey;
    return (jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsx("span", { children: "Controller connection" }), jsxRuntimeExports.jsxs("select", { value: key(target), onChange: (event) => onChange(profiles.find((item) => key(item.binding) === event.target.value)?.binding || null), children: [jsxRuntimeExports.jsx("option", { value: "", children: "Choose a linked controller" }), profiles
                        .filter((item) => item.binding)
                        .map((item) => (jsxRuntimeExports.jsx("option", { value: key(item.binding), children: item.nickname }, item.id)))] })] }));
}
function humanSummary(value) {
    if (typeof value.summary === 'string')
        return value.summary;
    if (typeof value.message === 'string')
        return value.message;
    return Object.entries(value)
        .filter(([, item]) => typeof item === 'string')
        .map(([key, item]) => `${key.replaceAll('_', ' ')}: ${item}`)
        .join('\n');
}
function statusPart(status, key) {
    return status && object(status[key]) ? status[key] : {};
}
function serviceState(status, key) {
    const value = statusPart(statusPart(status, 'services'), key);
    return {
        active: value.active === true,
        enabled: value.enabled === true,
        state: text(value.state, 'unknown'),
    };
}

const AppContext = reactExports.createContext(null);
function useApp() {
    const value = reactExports.useContext(AppContext);
    if (!value)
        throw new Error('App context missing');
    return value;
}

/** Spatial navigation follows the rendered layout, including zoom and wrapping. */
function nearest(current, candidates, direction, rectangle) {
    const origin = rectangle(current), x = origin.left + origin.width / 2, y = origin.top + origin.height / 2;
    let best, score = Infinity;
    for (const item of candidates) {
        if (item === current)
            continue;
        const rect = rectangle(item), dx = rect.left + rect.width / 2 - x, dy = rect.top + rect.height / 2 - y;
        const forward = direction === 'right' ? dx : direction === 'left' ? -dx : direction === 'down' ? dy : -dy;
        if (forward <= 4)
            continue;
        const cross = direction === 'left' || direction === 'right' ? Math.abs(dy) : Math.abs(dx);
        const candidate = forward + cross * 3 + Math.hypot(dx, dy) * 0.1;
        if (candidate < score) {
            best = item;
            score = candidate;
        }
    }
    return best;
}
const selector = 'button:not(:disabled),a[href],input:not(:disabled),select:not(:disabled),textarea:not(:disabled),summary,[tabindex="0"]';
const editable = (item) => item instanceof HTMLInputElement ||
    item instanceof HTMLSelectElement ||
    item instanceof HTMLTextAreaElement ||
    item?.getAttribute('contenteditable') === 'true';
function activeDialog() {
    return (document.activeElement?.closest('dialog[open]') ||
        [...document.querySelectorAll('dialog[open]')].at(-1) ||
        null);
}
function moveFocus(direction) {
    const scope = activeDialog() || document;
    const candidates = [...scope.querySelectorAll(selector)].filter((item) => item.getClientRects().length && !item.closest('[inert]'));
    const active = document.activeElement;
    const next = candidates.includes(active)
        ? nearest(active, candidates, direction, (item) => item.getBoundingClientRect())
        : candidates[0];
    next?.focus();
    next?.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'instant' });
}
// Share the navigation poll so the same button never goes to both consumers.
let capture;
function captureGamepad(listener) {
    capture = listener;
    return () => {
        if (capture === listener)
            capture = undefined;
    };
}
function installNavigation(back) {
    let frame = 0, resumeOnRelease = false, lastMove = 0, held = '', lastSelect = false, lastBack = false;
    function key(event) {
        if (event.altKey || event.ctrlKey || event.metaKey || editable(document.activeElement))
            return;
        const directions = {
            ArrowLeft: 'left',
            ArrowRight: 'right',
            ArrowUp: 'up',
            ArrowDown: 'down',
        };
        const direction = directions[event.key];
        if (direction) {
            event.preventDefault();
            moveFocus(direction);
        }
        else if (event.key === 'Escape' && !document.querySelector('dialog[open]'))
            back();
    }
    function tick(now) {
        if (!document.hidden) {
            let pads = [];
            try {
                pads = Array.from(navigator.getGamepads?.() || []);
            }
            catch {
                /* Keyboard and pointer remain available. */
            }
            const pad = pads.find((item) => item?.connected && item.mapping === 'standard');
            if (capture) {
                resumeOnRelease = true;
                if (!activeDialog())
                    capture(pads);
            }
            else if (resumeOnRelease) {
                // Canceling with the pointer while holding A or B must not click or go back.
                resumeOnRelease = pads.some((item) => item?.connected &&
                    item.mapping === 'standard' &&
                    (item.buttons.some((button) => button.pressed) ||
                        item.axes.some((axis) => Math.abs(axis) > 0.65)));
                lastSelect = lastBack = false;
                held = '';
            }
            else if (pad) {
                const pressed = (index) => pad.buttons[index]?.pressed || false;
                const x = pad.axes[0] || 0, y = pad.axes[1] || 0;
                const direction = pressed(12) || y < -0.65
                    ? 'up'
                    : pressed(13) || y > 0.65
                        ? 'down'
                        : pressed(14) || x < -0.65
                            ? 'left'
                            : pressed(15) || x > 0.65
                                ? 'right'
                                : '';
                if (direction && (held !== direction || now - lastMove > 240)) {
                    if (document.activeElement instanceof HTMLSelectElement) {
                        const select = document.activeElement;
                        select.selectedIndex = Math.max(0, Math.min(select.options.length - 1, select.selectedIndex + (direction === 'down' || direction === 'right' ? 1 : -1)));
                        select.dispatchEvent(new Event('change', { bubbles: true }));
                    }
                    else
                        moveFocus(direction);
                    lastMove = now;
                }
                held = direction;
                const select = pressed(0), goBack = pressed(1);
                if (select && !lastSelect && document.activeElement instanceof HTMLElement)
                    document.activeElement.click();
                if (goBack && !lastBack) {
                    const dialog = activeDialog();
                    if (dialog)
                        dialog.dispatchEvent(new Event('cancel', { cancelable: true }));
                    else
                        back();
                }
                lastSelect = select;
                lastBack = goBack;
            }
            else {
                lastSelect = false;
                lastBack = false;
                held = '';
            }
        }
        frame = requestAnimationFrame(tick);
    }
    document.addEventListener('keydown', key);
    frame = requestAnimationFrame(tick);
    return () => {
        document.removeEventListener('keydown', key);
        cancelAnimationFrame(frame);
    };
}

const choices$1 = {
    install: {
        title: 'Plex HTPC',
        action: 'Install Plex HTPC',
        description: 'This download may take several minutes. To remove Plex later, use your software center.',
    },
    shortcut: {
        title: 'Big Picture shortcut',
        action: 'Add Plex to Steam',
        description: 'Back up existing shortcuts, then add Plex HTPC and missing artwork to the native Steam library. Keep Steam closed until this finishes.',
        remove: 'Remove Plex shortcut',
        undo: 'Remove the shortcut and unchanged artwork added by PudgyPad. Plex HTPC stays installed.',
    },
    art: {
        title: 'Library artwork',
        action: 'Add Plex artwork',
        description: 'Fill empty artwork slots for this shortcut. Your custom images stay in place.',
        remove: 'Remove Plex artwork',
        undo: 'Remove only unchanged artwork created by PudgyPad. Keep the Steam shortcut.',
    },
    layout: {
        title: 'Controller templates',
        action: 'Install Plex controls',
        description: 'Make the XInput templates available to all Steam accounts on this desktop. Your current layout stays active until you apply a template in Steam.',
        remove: 'Remove Plex controls',
        undo: 'Remove the local templates for all Steam accounts on this desktop. To switch away from an active layout, select another in Steam.',
    },
};
const labels$1 = {
    available: 'Available',
    managed: 'Set by PudgyPad',
    already: 'Already set',
    unavailable: 'Unavailable',
};
const controls = [
    ['D-pad', 'Navigate', 'Arrow keys'],
    ['A', 'Select', 'Enter'],
    ['B', 'Go back', 'Esc'],
    ['X', 'Play or pause', 'Space'],
    ['Y', 'Toggle subtitles', 'S'],
    ['LB / RB', 'Rewind / fast-forward', 'R / F'],
    ['Start', 'Show information', 'I'],
    ['Select', 'Plex home', 'H'],
    ['Hold Select', 'Exit Plex', 'E'],
];
function PlexSetup() {
    const app = useApp();
    const [review, setReview] = reactExports.useState(null);
    const [loading, setLoading] = reactExports.useState(true);
    const [problem, setProblem] = reactExports.useState('');
    const load = reactExports.useCallback(async (account = '') => {
        setLoading(true);
        try {
            const result = await app.client.read('plex_check', account ? { account } : {});
            setReview(result);
            setProblem(result.problem);
        }
        catch (error) {
            setReview(null);
            setProblem(error instanceof Error ? error.message : 'Couldn’t check Plex HTPC.');
        }
        finally {
            setLoading(false);
        }
    }, [app.client]);
    reactExports.useEffect(() => {
        void load();
    }, [load]);
    const account = review?.account || '';
    const installed = review?.options.some((item) => item.id === 'install' && item.state === 'already');
    const hasShortcut = review?.options.some((item) => item.id === 'shortcut' && (item.state === 'managed' || item.state === 'already'));
    return (jsxRuntimeExports.jsxs("section", { "aria-label": "Plex HTPC setup", "aria-busy": loading, children: [jsxRuntimeExports.jsxs("div", { className: "button-row", children: [jsxRuntimeExports.jsx("h3", { children: "Plex in Big Picture" }), jsxRuntimeExports.jsxs("button", { className: "text-button", disabled: loading, onClick: () => void load(account), children: [jsxRuntimeExports.jsx(Icon, { name: "refresh" }), " Recheck Plex"] })] }), loading && !review && jsxRuntimeExports.jsx(Loader, { label: "Checking Plex HTPC and Steam\u2026" }), problem && jsxRuntimeExports.jsx(Notice, { tone: "warning", children: problem }), review?.running && !problem && (jsxRuntimeExports.jsx(Notice, { children: "Choose Steam \u2192 Exit, then Recheck Plex before changing your Steam library or controls." })), review && review.accounts.length > 1 && (jsxRuntimeExports.jsxs("fieldset", { className: "button-row", disabled: loading, children: [jsxRuntimeExports.jsx("legend", { children: "Choose the Steam account for the shortcut and artwork." }), review.accounts.map((id) => (jsxRuntimeExports.jsxs("button", { className: id === account ? 'button primary' : 'button secondary', "aria-pressed": id === account, onClick: () => void load(id), children: ["Steam account ", id] }, id)))] })), jsxRuntimeExports.jsx("div", { className: "settings-grid console-options", children: review?.options.map((option) => {
                    const choice = choices$1[option.id];
                    const undo = option.state === 'managed';
                    const button = undo && 'remove' in choice ? choice.remove : choice.action;
                    const description = undo && 'undo' in choice ? choice.undo : choice.description;
                    const perAccount = option.id === 'shortcut' || option.id === 'art';
                    const blocked = (review.running && option.id !== 'install') ||
                        (perAccount && review.accounts.length > 1 && !account);
                    function confirm() {
                        app.confirm({
                            title: button + '?',
                            description,
                            summary: account && perAccount
                                ? 'Steam account ' + account + ' · ' + option.detail
                                : option.detail,
                            button,
                            onConfirm: async () => {
                                await app.run('plex_apply', { feature: option.id, account, undo, review: option.review, confirm: true }, button);
                                await load(account);
                            },
                        });
                    }
                    return (jsxRuntimeExports.jsxs("section", { className: "console-option", children: [jsxRuntimeExports.jsxs("h3", { children: [choice.title, " ", jsxRuntimeExports.jsx("span", { className: "badge", children: labels$1[option.state] })] }), jsxRuntimeExports.jsx("p", { children: option.detail }), (option.state === 'available' || undo) && (jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !app.canChange || loading || blocked || !option.review, onClick: confirm, children: button }))] }, option.id));
                }) }), hasShortcut && installed && (jsxRuntimeExports.jsxs(Notice, { title: "Finish in Steam", children: ["Choose Plex HTPC in Big Picture. If you installed the templates, enable Steam Input for Plex and select Controller Layout \u2192 current layout \u2192 Templates \u2192 PudgyPad Plex HTPC \u2192 Apply Layout. Launch Plex and sign in the first time.", !review?.running && (jsxRuntimeExports.jsx("div", { className: "button-row", children: jsxRuntimeExports.jsxs("button", { className: "button secondary", disabled: !app.canChange || loading, onClick: async () => {
                                await app.run('steam_launch', {}, 'Open Steam Big Picture');
                                await load(account);
                            }, children: [jsxRuntimeExports.jsx(Icon, { name: "steam" }), " Open Steam Big Picture"] }) }))] })), jsxRuntimeExports.jsxs("details", { className: "details", children: [jsxRuntimeExports.jsx("summary", { children: "Plex controller buttons" }), jsxRuntimeExports.jsx("p", { children: "Hold Select for one second to exit Plex. To set up the buttons manually in Steam, use the keys shown here." }), jsxRuntimeExports.jsx("dl", { className: "fact-list", children: controls.map(([input, action, key]) => (jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("dt", { children: input }), jsxRuntimeExports.jsxs("dd", { children: [action, " ", jsxRuntimeExports.jsx("kbd", { children: key })] })] }, input))) })] })] }));
}

const choices = {
    steam: {
        title: 'Steam Big Picture',
        action: 'Start Big Picture at login',
        restore: 'Remove Big Picture startup',
        description: 'Steam can start even if you closed it before signing out. Your wake routine stays the same.',
        undo: 'Remove only the startup entry PudgyPad added. Steam can still start through its own settings.',
    },
    cursor: {
        title: 'Hide the idle pointer',
        action: 'Hide the pointer after 5 seconds',
        restore: 'Restore pointer settings',
        description: 'The pointer hides after five seconds of inactivity across the desktop. Sign out and back in to test it.',
        undo: 'Restore the previous pointer settings in Plasma.',
    },
    lock: {
        title: 'Skip automatic screen locking',
        action: 'Turn off automatic locking',
        restore: 'Restore screen locking',
        description: 'Display power saving stays as it is. Sign out and back in to test this change.',
        undo: 'Restore your previous Plasma lock settings. Check Screen Locking in KDE to see when a password is required.',
        risk: 'Anyone nearby could wake the PC, read your files and use signed-in apps.',
        acknowledgment: 'I understand my desktop can stay unlocked when I walk away.',
    },
    login: {
        title: 'Automatic login',
        action: 'Open KDE Login Screen',
        description: 'Choose your account and Plasma session. Leave automatic relogin after logout off. Select Apply and approve the change there. To undo, clear automatic login in KDE.',
        risk: 'Anyone who starts this PC could use your account and make purchases. Keep password protection on shared PCs.',
        acknowledgment: 'I understand automatic login can give others access to my account without a password.',
    },
};
const labels = {
    available: 'Available',
    managed: 'Set by PudgyPad',
    already: 'Already set',
    unavailable: 'Unavailable',
    manual: 'Finish in KDE',
};
function ConsoleSetup({ wizard = false }) {
    const [view, setView] = reactExports.useState('prompt');
    const expanded = view === 'expanded';
    const toggle = reactExports.useRef(null);
    const title = reactExports.useId();
    return (jsxRuntimeExports.jsxs("section", { className: "panel console-setup", "aria-labelledby": title, children: [jsxRuntimeExports.jsxs("div", { className: "section-heading", children: [jsxRuntimeExports.jsxs("h2", { id: title, children: [jsxRuntimeExports.jsx(Icon, { name: "tv" }), "Console setup"] }), jsxRuntimeExports.jsx("span", { className: "badge", children: "Optional" })] }), view === 'skipped' ? (jsxRuntimeExports.jsx("p", { children: "Skipped. You can return to Console setup in Settings." })) : (jsxRuntimeExports.jsx("p", { children: "Start Steam in Big Picture, add Plex HTPC, hide the idle pointer or review sign-in and screen locking. You choose and confirm each change separately." })), jsxRuntimeExports.jsxs("div", { className: "button-row", children: [jsxRuntimeExports.jsx("button", { className: "button secondary", ref: toggle, "aria-expanded": expanded, onClick: () => setView(expanded ? 'closed' : 'expanded'), children: expanded ? 'Close console options' : 'Review console options' }), jsxRuntimeExports.jsx("button", { className: "button secondary", "aria-expanded": view === 'plex', onClick: () => setView(view === 'plex' ? 'closed' : 'plex'), children: view === 'plex' ? 'Close Plex HTPC' : 'Review Plex HTPC' }), wizard && view === 'prompt' && (jsxRuntimeExports.jsx("button", { className: "text-button", onClick: () => {
                            setView('skipped');
                            toggle.current?.focus();
                        }, children: "Skip for now" }))] }), expanded && jsxRuntimeExports.jsx(ConsoleOptions, {}), view === 'plex' && jsxRuntimeExports.jsx(PlexSetup, {})] }));
}
function ConsoleOptions() {
    const app = useApp();
    const [options, setOptions] = reactExports.useState([]);
    const [loading, setLoading] = reactExports.useState(true);
    const [problem, setProblem] = reactExports.useState('');
    const load = reactExports.useCallback(async () => {
        setLoading(true);
        try {
            const result = await app.client.read('console_check');
            setOptions(result.options);
            setProblem('');
        }
        catch (error) {
            setOptions([]);
            setProblem(error instanceof Error ? error.message : 'Couldn’t check console options.');
        }
        finally {
            setLoading(false);
        }
    }, [app.client]);
    reactExports.useEffect(() => {
        void load();
    }, [load]);
    function review(option) {
        const choice = choices[option.id];
        const undo = option.state === 'managed';
        const button = undo && 'restore' in choice ? choice.restore : choice.action;
        const risk = !undo && 'risk' in choice ? choice.risk : '';
        const description = undo && 'undo' in choice ? choice.undo : choice.description;
        app.confirm({
            title: button + '?',
            description: risk ? risk + ' ' + description : description,
            summary: option.detail,
            danger: !!risk,
            acknowledgment: !undo && 'acknowledgment' in choice ? choice.acknowledgment : undefined,
            button,
            onConfirm: async () => {
                await app.run('console_apply', {
                    feature: option.id,
                    undo,
                    review: option.review,
                    confirm: true,
                    ...(risk ? { accept_risk: true } : {}),
                }, button);
                await load();
            },
        });
    }
    return (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [problem && jsxRuntimeExports.jsx(Notice, { tone: "warning", children: problem }), loading && !options.length && jsxRuntimeExports.jsx(Loader, { label: "Checking desktop settings\u2026" }), jsxRuntimeExports.jsx("div", { className: "settings-grid console-options", children: options.map((option) => {
                    const choice = choices[option.id];
                    const undo = option.state === 'managed';
                    const enabled = option.state === 'available' || option.state === 'manual' || undo;
                    return (jsxRuntimeExports.jsxs("section", { className: "console-option", children: [jsxRuntimeExports.jsxs("h3", { children: [choice.title, " ", jsxRuntimeExports.jsx("span", { className: "badge", children: labels[option.state] })] }), jsxRuntimeExports.jsx("p", { children: option.detail }), enabled && !undo && jsxRuntimeExports.jsx("p", { children: choice.description }), option.state !== 'unavailable' && 'risk' in choice && (jsxRuntimeExports.jsx("p", { className: "console-risk", children: choice.risk })), enabled && (jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !app.canChange || loading || !option.review, onClick: () => review(option), children: undo && 'restore' in choice ? choice.restore : choice.action }))] }, option.id));
                }) }), jsxRuntimeExports.jsx("div", { className: "button-row", children: jsxRuntimeExports.jsxs("button", { className: "text-button", disabled: loading, onClick: () => void load(), children: [jsxRuntimeExports.jsx(Icon, { name: "refresh" }), " Recheck console options"] }) })] }));
}

function downloadJson(report, filename) {
    const blob = new Blob([JSON.stringify(report, null, 2) + '\n'], {
        type: 'application/json',
    });
    const url = URL.createObjectURL(blob), link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
}
/** The server supplies an allowlisted report for one selected connection. */
async function exportReport(client, target) {
    const result = await client.read('support_report', { target });
    if (!object(result.report))
        throw new Error('The selected support report could not be read. Refresh its current state and try again.');
    downloadJson(result.report, `button-buddy-report-${new Date().toISOString().slice(0, 10)}.json`);
}
/** Keep the manual draft exactly as supplied; no test or hardware result is inferred. */
function downloadSystemReport(report) {
    if (!object(report))
        throw new Error('A system report draft is not available. Reload it first.');
    downloadJson(report, `button-buddy-system-report-${new Date().toISOString().slice(0, 10)}.json`);
}

// Browser standard gamepad indices. Codes 16–19 represent right-stick directions,
// never the browser's Home button. The host translates these to Linux xpad inputs.
const inputNames = {
    0: 'A',
    1: 'B',
    2: 'X',
    3: 'Y',
    4: 'LB',
    5: 'RB',
    6: 'LT',
    7: 'RT',
    8: 'Back',
    9: 'Start',
    10: 'Left stick click',
    11: 'Right stick click',
    16: 'Right stick left',
    17: 'Right stick right',
    18: 'Right stick up',
    19: 'Right stick down',
};
const xbox = /\b(?:vendor: 045e product: 028e|045e-028e)\b/i;
function signals(pad) {
    const active = [];
    pad.buttons.forEach((button, index) => {
        if (button.pressed || button.value > 0.5)
            active.push(index < 12 ? index : -1);
    });
    pad.axes.forEach((value, index) => {
        if (Math.abs(value) > 0.65) {
            active.push(index === 2 || index === 3 ? 16 + (index - 2) * 2 + Number(value > 0) : -1);
        }
    });
    return active;
}
/** Accept a single press only after a neutral frame on each side of it. */
class N64Reader {
    pending = null;
    armed = false;
    padIndex;
    retry = false;
    hint = '';
    block(reason, retry = false) {
        this.armed = false;
        this.pending = null;
        this.hint = reason;
        this.retry = retry;
    }
    sample(pads, taken) {
        const connected = pads.filter((pad) => pad?.connected);
        const pad = connected[0];
        if (!pad) {
            this.block('Tap a button and release it so the browser can see the controller.');
        }
        else if (connected.length !== 1) {
            this.block('Disconnect other controllers and try again.');
        }
        else if (pad.mapping !== 'standard' || !xbox.test(pad.id)) {
            this.block('Use the 8BitDo adapter in XInput mode. The browser must identify it as 045e:028e with standard controls.');
        }
        else if (this.padIndex !== undefined && this.padIndex !== pad.index) {
            this.block('The controller changed. Start over with one adapter.');
        }
        else {
            this.padIndex = pad.index;
            const active = signals(pad);
            const code = active[0];
            if (code === undefined) {
                this.armed = true;
                if (this.pending !== null) {
                    const result = this.pending;
                    this.pending = null;
                    this.hint = '';
                    return result;
                }
                if (!this.retry)
                    this.hint = '';
            }
            else if (!this.armed) {
                if (!this.retry)
                    this.hint = 'Release all controls first.';
            }
            else if (active.length > 1 || (this.pending !== null && code !== this.pending)) {
                this.block('Try again with just one button. Release it fully before the next press.', true);
            }
            else if (code < 0) {
                this.block('Try again without moving the left stick or pressing the D-pad or Home.', true);
            }
            else if (taken.includes(code)) {
                this.block('Try again. ' +
                    inputNames[code] +
                    ' is already assigned. Undo the earlier press if needed.', true);
            }
            else {
                this.retry = false;
                this.pending = code;
                this.hint = 'Release to record ' + inputNames[code] + '.';
            }
        }
        return undefined;
    }
}

const projects = { zelda64: 'Zelda 64: Recompiled', banjo: 'Banjo: Recompiled' };
function Learn({ steps, finish, cancel, }) {
    const [inputs, setInputs] = reactExports.useState([]);
    const [hint, setHint] = reactExports.useState('');
    const [reader, setReader] = reactExports.useState(() => new N64Reader());
    reactExports.useLayoutEffect(() => {
        return captureGamepad((pads) => {
            const input = reader.sample(pads, inputs);
            if (reader.hint !== hint)
                setHint(reader.hint);
            if (input === undefined)
                return;
            const next = [...inputs, input];
            if (next.length === steps.length)
                finish(next);
            else
                setInputs(next);
        });
    }, [inputs, reader, hint, steps, finish]);
    function retry(keep) {
        setInputs(keep);
        setHint('');
        setReader(new N64Reader());
    }
    return (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsxs("div", { role: "status", children: [jsxRuntimeExports.jsxs("p", { className: "eyebrow", children: ["Button ", inputs.length + 1, " of ", steps.length] }), jsxRuntimeExports.jsxs("h3", { children: ["Press ", steps[inputs.length]?.button] }), jsxRuntimeExports.jsx("p", { children: hint || 'Press and release just this button on the N64 controller.' }), inputs.length > 0 && (jsxRuntimeExports.jsxs("p", { className: "subtle", children: ["Last press \u00B7 ", steps[inputs.length - 1]?.button, " \u2192 ", inputNames[inputs.at(-1)]] }))] }), jsxRuntimeExports.jsxs("div", { className: "button-row", children: [jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !inputs.length, onClick: () => retry(inputs.slice(0, -1)), children: "Undo last press" }), jsxRuntimeExports.jsx("button", { className: "button secondary", onClick: () => retry([]), children: "Start over" }), jsxRuntimeExports.jsx("button", { className: "text-button", onClick: cancel, children: "Cancel learning" })] })] }));
}
function Flags({ game, layout, direct }) {
    const text = reactExports.useRef(null);
    const [status, setStatus] = reactExports.useState('');
    async function copy() {
        try {
            await navigator.clipboard.writeText(layout.options);
            setStatus('Copied. Paste the flags into ' + game + ' in Quiver.');
        }
        catch {
            text.current?.focus();
            text.current?.select();
            setStatus('Copy the selected launch flags with Ctrl+C.');
        }
    }
    return (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsxs("h3", { children: ["Use this layout for ", game] }), direct && (jsxRuntimeExports.jsx("p", { children: "Copy both settings together. One lets Linux handle Nintendo Classic controllers in this game only. The other maps the N64 buttons, including ZR to open the game menu." })), jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsx("span", { children: "Launch flags" }), jsxRuntimeExports.jsx("textarea", { readOnly: true, ref: text, rows: 4, value: layout.options })] }), jsxRuntimeExports.jsx("button", { className: "button primary", onClick: () => void copy(), children: "Copy launch flags" }), jsxRuntimeExports.jsx("p", { role: "status", children: status }), jsxRuntimeExports.jsxs("ol", { className: "action-list", children: [jsxRuntimeExports.jsxs("li", { children: ["Open this game in Quiver and choose", ' ', jsxRuntimeExports.jsx("strong", { children: "Manage \u2192 Setup \u2192 Launch options \u2192 Launch flags" }), "."] }), jsxRuntimeExports.jsxs("li", { children: ["Paste the flags at the start.", ' ', layout.existing && jsxRuntimeExports.jsx("strong", { children: "Keep your existing flags after one space. " }), "Save the changes."] }), jsxRuntimeExports.jsx("li", { children: "Start the game in Quiver and test A, B, Z, R and all four C buttons. If Steam changes the inputs, use the game\u2019s own Quiver shortcut in Steam and disable Steam Input for that shortcut only." })] }), jsxRuntimeExports.jsxs("p", { className: "subtle", children: ["Other pads with the same device ID may use this layout in this game too. To undo, remove", ' ', direct ? 'both copied settings' : 'the copied flag', " from Launch flags and restore any Steam Input setting you changed on the shortcut."] })] }));
}
function QuiverLayout() {
    const app = useApp();
    const [project, setProject] = reactExports.useState('zelda64');
    const [connection, setConnection] = reactExports.useState('bluetooth');
    const direct = connection === 'bluetooth';
    const [layout, setLayout] = reactExports.useState(null);
    const [inputs, setInputs] = reactExports.useState([]);
    const [loading, setLoading] = reactExports.useState(false);
    const [learning, setLearning] = reactExports.useState(false);
    async function check(learned) {
        setLearning(false);
        setLoading(true);
        setLayout(null);
        setInputs(learned);
        try {
            const params = !direct && learned.length
                ? { project, connection, inputs: learned }
                : { project, connection };
            setLayout(await app.client.read('quiver_layout', params));
        }
        catch (error) {
            app.report(error);
        }
        finally {
            setLoading(false);
        }
    }
    return (jsxRuntimeExports.jsxs("section", { className: "panel", "aria-labelledby": "quiver-title", children: [jsxRuntimeExports.jsx("h2", { id: "quiver-title", children: "Quiver layouts" }), jsxRuntimeExports.jsx("p", { children: "Try the original controls with a Nintendo Switch Online (NSO) N64 controller. Save the launch flags in Quiver to apply the layout to one game. Checking a layout does not change wake settings or test whether the controller can wake your PC." }), jsxRuntimeExports.jsxs("div", { className: "shortcut-layout", children: [jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsx("span", { children: "Quiver project" }), jsxRuntimeExports.jsx("select", { disabled: loading || learning, value: project, onChange: (event) => {
                                    setProject(event.target.value);
                                    setLayout(null);
                                }, children: Object.entries(projects).map(([value, name]) => (jsxRuntimeExports.jsx("option", { value: value, children: name }, value))) })] }), jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsx("span", { children: "Controller connection" }), jsxRuntimeExports.jsxs("select", { disabled: loading || learning, value: connection, onChange: (event) => {
                                    setConnection(event.target.value);
                                    setInputs([]);
                                    setLayout(null);
                                }, children: [jsxRuntimeExports.jsx("option", { value: "bluetooth", children: "Direct Bluetooth" }), jsxRuntimeExports.jsx("option", { value: "xinput", children: "8BitDo adapter (XInput)" })] })] }), jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: loading || learning, onClick: () => void check(inputs), children: loading ? 'Checking…' : 'Check Quiver' })] }), !layout && !loading && !inputs.length && (jsxRuntimeExports.jsx("p", { className: "subtle", children: direct
                    ? 'Pair the controller directly with your PC in Bluetooth settings and connect it before checking. No button learning is needed.'
                    : 'Connect the controller through one 8BitDo USB adapter in XInput mode before checking.' })), !layout && inputs.length > 0 && !loading && (jsxRuntimeExports.jsx("p", { className: "subtle", children: "Check Quiver to reuse the buttons learned on this page with the same adapter." })), layout && (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx(Notice, { tone: layout.ready ? 'info' : 'warning', children: layout.message }), layout.camera && (jsxRuntimeExports.jsx("p", { className: "subtle", children: "Dual-analog camera is on. These assignments send C presses as buttons so they won\u2019t move the camera." })), learning ? (jsxRuntimeExports.jsx(Learn, { steps: layout.steps, finish: (learned) => void check(learned), cancel: () => setLearning(false) })) : (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [layout.ready && layout.options && (jsxRuntimeExports.jsx(Flags, { game: projects[project], layout: layout, direct: direct })), layout.ready && !direct && (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("p", { className: "subtle", children: "Connect only this controller. Gamepad navigation pauses while learning. Use a keyboard or mouse to retry or cancel." }), jsxRuntimeExports.jsx("button", { className: "button secondary", onClick: () => setLearning(true), children: inputs.length ? 'Relearn buttons' : 'Learn buttons' })] })), jsxRuntimeExports.jsxs("details", { className: "details", open: !layout.ready || !!layout.options, children: [jsxRuntimeExports.jsx("summary", { children: layout.options ? 'Review button assignments' : 'Manual Steam Input layout' }), jsxRuntimeExports.jsx("p", { children: "These outputs assume the game\u2019s default controls. Check any custom bindings first. For manual setup, skip the Quiver flags, enable Steam Input on the game\u2019s own shortcut and assign the matching outputs there." }), jsxRuntimeExports.jsx("dl", { className: "fact-list", children: layout.steps.map(({ button, output }, index) => (jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsxs("dt", { children: [button, inputs[index] !== undefined && ' · adapter ' + inputNames[inputs[index]]] }), jsxRuntimeExports.jsx("dd", { children: output })] }, button))) }), jsxRuntimeExports.jsxs("p", { children: ["The D-pad, left stick and Guide keep their usual inputs.", ' ', !direct &&
                                                'If two buttons send the same signal, check your adapter mode. PudgyPad needs ten distinct inputs.'] })] })] }))] }))] }));
}

function documentLink(value) {
    if (typeof value !== 'string')
        return false;
    try {
        return new URL(value).protocol === 'https:';
    }
    catch {
        return false;
    }
}
/** This is a blank contribution draft, independent of controller diagnostics. */
async function readWakeResearch(client) {
    const result = await client.read('wake_research');
    if (typeof result.prompt !== 'string' ||
        !result.prompt.trim() ||
        !object(result.report) ||
        !documentLink(result.documentation_url) ||
        !documentLink(result.contribution_url))
        throw new Error('The wake research resources could not be read. Reopen PudgyPad from your launcher and try again.');
    return {
        prompt: result.prompt,
        report: result.report,
        documentation_url: result.documentation_url,
        contribution_url: result.contribution_url,
    };
}

function WakeResearch() {
    const app = useApp(), [resources, setResources] = reactExports.useState(null), [loading, setLoading] = reactExports.useState(true), [expanded, setExpanded] = reactExports.useState(false), [selectPrompt, setSelectPrompt] = reactExports.useState(false), [copyMessage, setCopyMessage] = reactExports.useState(''), prompt = reactExports.useRef(null), promptId = reactExports.useId();
    const load = reactExports.useCallback(async () => {
        setLoading(true);
        try {
            setResources(await readWakeResearch(app.client));
        }
        catch (error) {
            app.report(error);
        }
        finally {
            setLoading(false);
        }
    }, [app.client, app.report]);
    reactExports.useEffect(() => {
        void load();
    }, [load]);
    reactExports.useEffect(() => {
        if (selectPrompt && expanded) {
            prompt.current?.focus();
            prompt.current?.select();
            setSelectPrompt(false);
        }
    }, [expanded, selectPrompt]);
    async function copyPrompt() {
        if (!resources)
            return;
        try {
            if (!navigator.clipboard?.writeText)
                throw new Error('Clipboard unavailable');
            await navigator.clipboard.writeText(resources.prompt);
            setCopyMessage('Prompt copied. Paste it into the AI tool you choose.');
        }
        catch {
            setExpanded(true);
            setSelectPrompt(true);
            setCopyMessage('Copy was unavailable. The prompt is selected below; copy it manually.');
        }
    }
    const remoteGuide = resources ? new URL(resources.documentation_url) : null;
    if (remoteGuide)
        remoteGuide.hash = 'physical-remote-power-button';
    return (jsxRuntimeExports.jsxs("section", { className: "panel", "aria-labelledby": "wake-research-title", children: [jsxRuntimeExports.jsx("h2", { id: "wake-research-title", children: "Explore wake options" }), jsxRuntimeExports.jsx("p", { children: "Interested in Wake-on-LAN? This starting prompt asks an AI to learn your exact motherboard, network adapter, BIOS, and Linux setup, then find the relevant manufacturer instructions. It keeps packet delivery, wake from sleep, and power-on after shutdown as separate tests." }), loading && !resources ? (jsxRuntimeExports.jsx(Loader, { label: "Loading wake resources\u2026" })) : resources ? (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsxs("div", { className: "button-row", children: [jsxRuntimeExports.jsx("button", { className: "button secondary", onClick: () => {
                                    void copyPrompt();
                                }, children: "Copy AI prompt" }), jsxRuntimeExports.jsxs("a", { href: resources.documentation_url, className: "text-button", target: "_blank", rel: "noreferrer", children: ["Read the wake guide ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] })] }), copyMessage && jsxRuntimeExports.jsx("p", { role: "status", children: copyMessage }), jsxRuntimeExports.jsxs("details", { className: "details", open: expanded, onToggle: (event) => setExpanded(event.currentTarget.open), children: [jsxRuntimeExports.jsx("summary", { children: "Read or select the AI prompt" }), jsxRuntimeExports.jsx("label", { className: "field", htmlFor: promptId, children: "Wake-on-LAN starting prompt" }), jsxRuntimeExports.jsx("textarea", { id: promptId, ref: prompt, readOnly: true, rows: 12, value: resources.prompt })] }), jsxRuntimeExports.jsx("p", { className: "subtle", children: "The prompt contains no collected hardware details. PudgyPad does not send it to an AI service. Review any details you choose to share with that service." }), jsxRuntimeExports.jsx("h3", { children: "Share what your whole setup can do" }), jsxRuntimeExports.jsx("p", { children: "Download a system report draft and fill in your reviewed hardware models and test results. Record Wake-on-LAN, USB standby power, USB wake, and each HDMI-CEC action separately, including what failed or remains untested. Include any BIOS changes, OS changes, and extra hardware needed on that same build." }), jsxRuntimeExports.jsxs("div", { className: "button-row", children: [jsxRuntimeExports.jsxs("button", { className: "button secondary", onClick: () => {
                                    try {
                                        downloadSystemReport(resources.report);
                                        app.message('System report draft downloaded. Fill it in and review before sharing.');
                                    }
                                    catch (error) {
                                        app.report(error);
                                    }
                                }, children: [jsxRuntimeExports.jsx(Icon, { name: "download" }), "Download system report draft"] }), jsxRuntimeExports.jsxs("a", { href: resources.contribution_url, className: "text-button", target: "_blank", rel: "noreferrer", children: ["How to contribute a result ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] })] }), jsxRuntimeExports.jsx(Notice, { title: "Your observations help the next builder.", children: "Every feature starts as not tested. Working builds, partial results, and documented limitations are all useful. Review the file before sharing it; nothing is uploaded." }), jsxRuntimeExports.jsx("h3", { children: "A physical remote is another option" }), jsxRuntimeExports.jsx("p", { children: "A compatible remote power-button receiver connects to the motherboard\u2019s power-switch header and acts like the case button. Check its motherboard connection and standby power requirements. This can help when the PC is in another room; a standalone remote does not require Home Assistant." }), jsxRuntimeExports.jsx("a", { href: remoteGuide.href, target: "_blank", rel: "noreferrer", children: "Read about the remote power-button fallback" })] })) : (jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: loading, onClick: () => {
                    void load();
                }, children: "Try loading wake resources again" }))] }));
}

const descriptions = {
    RESUME_DELAY: 'Give the TV a moment to wake before the saved routine runs.',
    OPEN_STEAM_BIG_PICTURE: 'Show Steam’s controller-friendly interface after resume.',
    START_STEAM: 'Allow the resume routine to launch Steam when it is not already running.',
    STEAM_CLIENT: 'Auto finds an available installation. Choose a specific installation if you use both.',
    WAKE_DISPLAY: 'Ask the desktop to turn screens on after resume.',
    REFRESH_DISPLAY_DPMS: 'Briefly turn display power off and back on. Cannot combine with screen power-on or mode cycling.',
    REFRESH_DISPLAY_MODE: 'Advanced fallback. A temporary resolution change can affect HDMI audio, HDR, VRR and multi-display behavior.',
    KSCREEN_OUTPUT: 'The display affected by an optional temporary mode change.',
    KSCREEN_TEMP_MODE: 'A different, supported timing used briefly before restoring the original mode.',
    KSCREEN_RETURN_MODE: 'Optional guard: only start if the current timing matches this value.',
};
function SettingsPage() {
    const app = useApp(), [settings, setSettings] = reactExports.useState(null), [values, setValues] = reactExports.useState({});
    const [outputs, setOutputs] = reactExports.useState([]), [displayError, setDisplayError] = reactExports.useState(''), [loading, setLoading] = reactExports.useState(true), [riskAccepted, setRiskAccepted] = reactExports.useState(false);
    const load = reactExports.useCallback(async () => {
        setLoading(true);
        try {
            const data = await app.client.read('settings_get');
            setSettings(data);
            setValues(data.settings);
            setRiskAccepted(false);
        }
        catch (error) {
            app.report(error);
        }
        finally {
            setLoading(false);
        }
    }, [app.client, app.report]);
    const loadDisplays = reactExports.useCallback(async () => {
        try {
            const data = await app.client.read('display_modes');
            setOutputs(data.outputs);
            setDisplayError('');
        }
        catch (error) {
            setDisplayError(error instanceof Error ? error.message : 'Display modes could not be read.');
        }
    }, [app.client]);
    reactExports.useEffect(() => {
        void load();
        void loadDisplays();
    }, [load, loadDisplays]);
    const changed = settings
        ? Object.fromEntries(Object.entries(values).filter(([key, value]) => value !== settings.settings[key]))
        : {};
    const conflict = values.REFRESH_DISPLAY_DPMS === '1' &&
        (values.WAKE_DISPLAY === '1' || values.REFRESH_DISPLAY_MODE === '1');
    const modeRisk = values.REFRESH_DISPLAY_MODE === '1';
    const modeChoices = {
        output: values.KSCREEN_OUTPUT,
        temporary: values.KSCREEN_TEMP_MODE,
        expected: values.KSCREEN_RETURN_MODE || '',
    };
    const preview = async () => app.client.read('display_cycle_preview', modeChoices);
    async function save() {
        if (!settings || !Object.keys(changed).length)
            return;
        try {
            const plan = modeRisk ? await preview() : null;
            app.confirm({
                title: 'Save your preferences?',
                description: modeRisk
                    ? settings.hdmi_warning
                    : 'These preferences apply to the next resume. The current display and Steam session stay as they are until a routine or test runs.',
                summary: plan?.summary ||
                    Object.entries(changed)
                        .map(([key, value]) => `${settings.fields.find((field) => field.key === key)?.label || key}: ${value === '1' ? 'On' : value === '0' ? 'Off' : value || 'Any current timing'}`)
                        .join('\n'),
                button: modeRisk ? 'Accept HDMI risk & save' : 'Save preferences',
                danger: modeRisk,
                onConfirm: async () => {
                    const result = await app.run('settings_save', {
                        changes: changed,
                        revision: settings.settings_revision,
                        ...(plan ? { accept_hdmi_risk: true, display_review: plan.review } : {}),
                    }, 'Save preferences');
                    if (result) {
                        setSettings(result);
                        setValues(result.settings);
                        setRiskAccepted(false);
                        await app.refresh();
                    }
                },
            });
        }
        catch (error) {
            app.report(error);
        }
    }
    async function testMode() {
        if (!settings)
            return;
        try {
            const plan = await preview();
            app.confirm({
                title: 'Test this temporary display mode?',
                description: settings.hdmi_warning,
                summary: plan.summary,
                danger: true,
                button: 'Accept HDMI risk & test',
                onConfirm: async () => {
                    const result = await app.run('display_cycle', {
                        ...modeChoices,
                        review: plan.review,
                        confirm: true,
                        accept_hdmi_risk: true,
                        ...(app.target ? { target: app.target } : {}),
                    }, 'Test temporary display mode');
                    if (result)
                        await loadDisplays();
                },
            });
        }
        catch (error) {
            app.report(error);
        }
    }
    return (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx(Heading, { eyebrow: "MAKE IT YOURS", title: "Your play routine.", actions: jsxRuntimeExports.jsxs("button", { className: "button secondary", disabled: loading, onClick: () => {
                        void load();
                        void loadDisplays();
                    }, children: [jsxRuntimeExports.jsx(Icon, { name: "refresh" }), "Reload settings"] }), children: "Choose what happens when your PC wakes. Your preferences stay on this PC." }), loading ? (jsxRuntimeExports.jsx(Loader, { label: "Reading your saved preferences\u2026" })) : settings ? (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("div", { className: "settings-grid", children: [...new Set(settings.fields.map((field) => field.group))].map((group) => (jsxRuntimeExports.jsxs("section", { className: "panel settings-group", children: [jsxRuntimeExports.jsx("h2", { children: group }), settings.fields
                                    .filter((field) => field.group === group)
                                    .map((field) => (jsxRuntimeExports.jsx(SettingInput, { field: field, value: values[field.key] || '', values: values, outputs: outputs, setValue: (value) => {
                                        setValues({ ...values, [field.key]: value });
                                        setRiskAccepted(false);
                                    } }, field.key)))] }, group))) }), conflict && (jsxRuntimeExports.jsx(Notice, { tone: "warning", title: "Choose one display recovery method.", children: "Screen power refresh cannot run together with screen power-on or display mode cycling. Turn off the other choices before saving." })), modeRisk && (jsxRuntimeExports.jsxs(Notice, { tone: "warning", title: "Review the HDMI risk before saving.", children: [jsxRuntimeExports.jsx("p", { children: settings.hdmi_warning }), jsxRuntimeExports.jsxs("label", { className: "check-field", children: [jsxRuntimeExports.jsx("input", { type: "checkbox", checked: riskAccepted, onChange: (event) => setRiskAccepted(event.target.checked) }), jsxRuntimeExports.jsx("span", { children: "I have reviewed this risk and prepared the connected audio equipment." })] })] })), jsxRuntimeExports.jsxs("div", { className: "settings-save", children: [jsxRuntimeExports.jsx("span", { children: Object.keys(changed).length
                                    ? `${Object.keys(changed).length} unsaved preference${Object.keys(changed).length === 1 ? '' : 's'}`
                                    : 'Preferences are up to date.' }), jsxRuntimeExports.jsx("button", { className: "button primary", disabled: !app.canChange ||
                                    !Object.keys(changed).length ||
                                    conflict ||
                                    (modeRisk && !riskAccepted), onClick: () => {
                                    void save();
                                }, children: "Review & save preferences" })] }), jsxRuntimeExports.jsxs("details", { className: "details advanced-display", children: [jsxRuntimeExports.jsx("summary", { children: "Display modes & a temporary test" }), jsxRuntimeExports.jsx("p", { children: "This advanced test changes one output\u2019s timing for two seconds, then attempts to restore its original timing. Confirm picture, HDMI audio, HDR, VRR, color, refresh rate, and other displays yourself afterward." }), displayError ? (jsxRuntimeExports.jsx(Notice, { tone: "warning", children: displayError })) : (jsxRuntimeExports.jsx("div", { className: "display-list", children: outputs.map((output) => (jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("strong", { children: output.name }), jsxRuntimeExports.jsx("span", { children: output.current_timing }), jsxRuntimeExports.jsxs("small", { children: [output.modes.length, " available timings"] })] }, output.name))) })), jsxRuntimeExports.jsxs("div", { className: "button-row", children: [jsxRuntimeExports.jsx("button", { className: "button secondary", onClick: () => {
                                            void loadDisplays();
                                        }, children: "Refresh display modes" }), jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !app.canChange || !outputs.length, onClick: () => {
                                            void testMode();
                                        }, children: "Review temporary mode test" })] })] })] })) : (jsxRuntimeExports.jsx(Notice, { tone: "warning", children: "Settings could not be loaded. The saved file is preserved. Use Help & recovery to inspect the current state." })), jsxRuntimeExports.jsx(ConsoleSetup, {}), jsxRuntimeExports.jsx(QuiverLayout, {}), jsxRuntimeExports.jsx(AutomationControls, {}), jsxRuntimeExports.jsx(ShortcutTools, {})] }));
}
function SettingInput({ field, value, values, outputs, setValue, }) {
    const id = `setting-${field.key}`;
    if (field.type === 'boolean')
        return (jsxRuntimeExports.jsxs("div", { className: "setting-row", children: [jsxRuntimeExports.jsxs("label", { htmlFor: id, children: [jsxRuntimeExports.jsx("strong", { children: field.label }), jsxRuntimeExports.jsx("small", { children: descriptions[field.key] })] }), jsxRuntimeExports.jsx("input", { className: "switch", type: "checkbox", role: "switch", id: id, checked: value === '1', onChange: (event) => setValue(event.target.checked ? '1' : '0') })] }));
    const output = outputs.find((output) => output.name === values.KSCREEN_OUTPUT);
    let options = field.options;
    if (field.key === 'KSCREEN_OUTPUT' && outputs.length)
        options = outputs.map((output) => ({
            value: output.name,
            label: `${output.name} · ${output.current_timing}`,
        }));
    else if (['KSCREEN_TEMP_MODE', 'KSCREEN_RETURN_MODE'].includes(field.key) && output)
        options = [
            ...(field.key === 'KSCREEN_RETURN_MODE' ? [{ value: '', label: 'Any current timing' }] : []),
            ...output.modes.map((mode) => ({
                value: mode.timing,
                label: mode.timing + (mode.id === output.current ? ' · current' : ''),
            })),
        ];
    if (options && !options.some((option) => option.value === value))
        options = [{ value, label: value ? `${value} · saved value` : 'Choose a value' }, ...options];
    return (jsxRuntimeExports.jsxs("label", { className: "field", htmlFor: id, children: [jsxRuntimeExports.jsx("span", { children: field.label }), options ? (jsxRuntimeExports.jsx("select", { id: id, value: value, onChange: (event) => setValue(event.target.value), children: options.map((option) => (jsxRuntimeExports.jsx("option", { value: option.value, children: option.label }, option.value))) })) : (jsxRuntimeExports.jsx("input", { id: id, type: field.type === 'integer' ? 'number' : 'text', min: field.minimum, max: field.maximum, maxLength: 80, value: value, onChange: (event) => setValue(event.target.value) })), jsxRuntimeExports.jsx("small", { children: descriptions[field.key] })] }));
}
function AutomationControls() {
    const app = useApp(), listener = serviceState(app.status, 'listener'), receiver = serviceState(app.status, 'receiver'), startup = statusPart(app.status, 'startup');
    const [devices, setDevices] = reactExports.useState([]), [choice, setChoice] = reactExports.useState(''), [trigger, setTrigger] = reactExports.useState('xbox');
    const [recovery, setRecovery] = reactExports.useState('');
    const load = reactExports.useCallback(async () => {
        const results = await Promise.allSettled([
            app.client
                .read('devices')
                .then((data) => setDevices(data.usb.filter((device) => device.target.kind === 'usb' && device.target.id.startsWith('2dc8:')))),
            app.client.read('recovery_status').then((data) => setRecovery(text(data.summary))),
        ]);
        for (const result of results)
            if (result.status === 'rejected')
                app.report(result.reason);
    }, [app.client, app.report]);
    reactExports.useEffect(() => {
        void load();
    }, [load]);
    const serviceAction = (title, description, action, parameters, button) => app.confirm({
        title,
        description,
        button,
        onConfirm: async () => {
            const result = await app.run(action, parameters, button);
            if (result) {
                await app.refresh();
                await load();
            }
        },
    });
    return (jsxRuntimeExports.jsxs("section", { className: "panel automation", children: [jsxRuntimeExports.jsxs("div", { className: "section-heading", children: [jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("p", { className: "eyebrow", children: "READY NEXT TIME" }), jsxRuntimeExports.jsx("h2", { children: "Background helpers & recovery" })] }), jsxRuntimeExports.jsx(Icon, { name: "shield" })] }), jsxRuntimeExports.jsx("p", { children: "These helpers belong to your desktop session and continue when this browser tab closes." }), jsxRuntimeExports.jsxs("div", { className: "service-rows", children: [jsxRuntimeExports.jsxs("div", { className: "service-row", children: [jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("strong", { children: "Resume helper" }), jsxRuntimeExports.jsxs("small", { children: [listener.active ? 'Running' : listener.state, " \u00B7", ' ', listener.enabled ? 'Starts at login' : 'Not enabled for login'] })] }), jsxRuntimeExports.jsx("button", { className: "button secondary small", disabled: !app.canChange, onClick: () => serviceAction(listener.active || listener.enabled
                                    ? 'Stop the resume helper?'
                                    : 'Enable the resume helper?', listener.active || listener.enabled
                                    ? 'Automatic display and Steam actions will stop until you enable the helper again.'
                                    : 'Run the saved display and Steam routine when this desktop resumes. The app checks for conflicting existing hooks.', 'listener', { enabled: !(listener.active || listener.enabled) }, listener.active || listener.enabled ? 'Stop resume helper' : 'Enable resume helper'), children: listener.active || listener.enabled ? 'Stop helper' : 'Enable helper' })] }), jsxRuntimeExports.jsxs("div", { className: "service-row", children: [jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("strong", { children: "Controller TV shortcut" }), jsxRuntimeExports.jsxs("small", { children: [receiver.active ? 'Watching the chosen receiver' : receiver.state, " \u00B7", ' ', receiver.enabled ? 'Starts at login' : 'Not enabled for login'] })] }), (receiver.active || receiver.enabled) && (jsxRuntimeExports.jsx("button", { className: "button secondary small", disabled: !app.canChange, onClick: () => serviceAction('Stop the controller TV shortcut?', 'Stop watching the receiver. Its USB wake settings and personal label will be preserved.', 'receiver', { enabled: false }, 'Stop controller shortcut'), children: "Stop shortcut" }))] })] }), jsxRuntimeExports.jsxs("details", { className: "details", children: [jsxRuntimeExports.jsx("summary", { children: "Choose the receiver shortcut manually" }), jsxRuntimeExports.jsx("p", { children: "Guided setup checks the recommended trigger. Use these controls when deliberately choosing another detected receiver or trigger." }), jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsx("span", { children: "Receiver" }), jsxRuntimeExports.jsxs("select", { value: choice, onChange: (event) => setChoice(event.target.value), children: [jsxRuntimeExports.jsx("option", { value: "", children: "Choose a detected receiver" }), devices.map((device) => (jsxRuntimeExports.jsxs("option", { value: targetKey(device.target), children: [deviceName(device), " \u00B7 ", targetLabel(device.target)] }, targetKey(device.target))))] })] }), jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsx("span", { children: "When to refresh the TV" }), jsxRuntimeExports.jsxs("select", { value: trigger, onChange: (event) => setTrigger(event.target.value), children: [jsxRuntimeExports.jsx("option", { value: "xbox", children: "First Xbox/Guide/Home tap after connection" }), jsxRuntimeExports.jsx("option", { value: "connect", children: "When the controller connects" })] })] }), jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !app.canChange || !choice, onClick: () => {
                            const device = devices.find((device) => targetKey(device.target) === choice);
                            if (device?.target.kind === 'usb')
                                serviceAction('Enable this controller TV shortcut?', `Watch ${targetLabel(device.target)} and request a TV refresh ${trigger === 'xbox' ? 'on the first standalone Xbox/Guide/Home tap after connection' : 'when the controller connects'}. Every screen goes off for two seconds and HDMI audio may briefly cut out. Check the physical result after applying.`, 'receiver', { enabled: true, id: device.target.id, port: device.target.port, trigger }, 'Enable controller shortcut');
                        }, children: "Review receiver shortcut" })] }), jsxRuntimeExports.jsxs("div", { className: "recovery-box", children: [jsxRuntimeExports.jsx("h3", { children: "Keep this setup after login" }), jsxRuntimeExports.jsx("p", { children: startup.enabled === true
                            ? 'Login recovery is enabled.'
                            : 'Save the current managed setup so it can be restored when you sign in.' }), !!startup.error && jsxRuntimeExports.jsx(Notice, { tone: "warning", children: text(startup.error) }), jsxRuntimeExports.jsxs("div", { className: "button-row", children: [jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !app.canChange, onClick: () => serviceAction('Save this setup for next login?', 'Save the current managed settings and helpers for login recovery. Later managed changes will keep the saved setup in sync.', 'startup', { operation: 'enable', confirm: true }, 'Save setup for login'), children: "Save setup for login" }), jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !app.canChange || startup.saved === false, onClick: () => serviceAction('Restore the saved setup?', 'Reapply the last saved managed settings and helpers after checking their current state. Review the saved summary below first.', 'startup', { operation: 'restore', confirm: true }, 'Restore saved setup'), children: "Restore saved setup" }), startup.enabled === true && (jsxRuntimeExports.jsx("button", { className: "text-button", disabled: !app.canChange, onClick: () => serviceAction('Turn off login recovery?', 'Stop automatic repair at login. This does not remove the controller label or its test history.', 'startup', { operation: 'disable', confirm: true }, 'Disable login recovery'), children: "Disable login recovery" }))] }), recovery && jsxRuntimeExports.jsx(Details, { title: "Saved setup details", value: recovery })] })] }));
}
const COMMUNITY_KEY = 'Ctrl+Alt+Shift+R';
function ShortcutTools({ compact = false, onStart, }) {
    const app = useApp(), [key, setKey] = reactExports.useState(COMMUNITY_KEY), [data, setData] = reactExports.useState(null), [loading, setLoading] = reactExports.useState(false), [mappingOpen, setMappingOpen] = reactExports.useState(false);
    const inspection = reactExports.useRef(0);
    const remember = reactExports.useCallback((result) => {
        setData(result);
        if (result.state === 'installed' && /^Ctrl\+Alt\+Shift\+[A-Z]$/.test(text(result.key)))
            setKey(text(result.key));
    }, []);
    const inspect = reactExports.useCallback(async () => {
        const request = ++inspection.current;
        setLoading(true);
        try {
            const result = await app.client.read('shortcut_inspect', { key });
            if (request !== inspection.current)
                return null;
            remember(result);
            return result;
        }
        catch (error) {
            if (request === inspection.current)
                app.report(error);
            return null;
        }
        finally {
            if (request === inspection.current)
                setLoading(false);
        }
    }, [app.client, app.report, key, remember]);
    reactExports.useEffect(() => {
        if (!compact)
            void inspect();
        return () => {
            inspection.current++;
        };
    }, [compact, inspect]);
    const prepare = async (route) => {
        // Recheck the live binding before review, even if the panel is already open.
        const current = await inspect();
        if (!current || !['available', 'installed'].includes(text(current.state)))
            return;
        const reviewedKey = text(current.key);
        if (!/^Ctrl\+Alt\+Shift\+[A-Z]$/.test(reviewedKey)) {
            app.report(new Error('The desktop shortcut could not be confirmed. Check its current state.'));
            return;
        }
        const community = route === 'community';
        if (community && reviewedKey !== COMMUNITY_KEY) {
            app.report(new Error(`Plasma uses ${reviewedKey}. Set up this shortcut manually in Steam.`));
            return;
        }
        const reviewedTarget = app.target ? { ...app.target } : null;
        const installed = current.state === 'installed';
        const desktop = installed
            ? `${reviewedKey} is already registered in Plasma.`
            : `Register ${reviewedKey} in Plasma.`;
        app.confirm({
            title: community
                ? 'Preview the PudgyPad layout in Steam?'
                : 'Set up the TV shortcut manually?',
            description: community
                ? `${desktop} Ask Steam to preview the layout. Applying it replaces your entire Guide Button Chord Layout. Save any custom chords first. Check the controller and bindings before choosing Apply Layout in Steam.`
                : `${desktop} Open Steam’s settings. You will still assign Xbox/Guide/Home + X to those keys and save the layout in Steam.`,
            button: community
                ? 'Open community layout'
                : installed
                    ? 'Open Steam'
                    : 'Prepare shortcut & open Steam',
            onConfirm: async () => {
                // A late inspection must not erase an installed shortcut or its
                // partial-success message while the Steam request is in progress.
                inspection.current++;
                setLoading(false);
                onStart?.();
                const result = await app.run('shortcut_prepare', {
                    key: reviewedKey,
                    confirm: true,
                    ...(community ? { community_layout: true } : {}),
                    ...(reviewedTarget ? { target: reviewedTarget } : {}),
                }, 'Prepare TV shortcut and open Steam');
                if (result) {
                    remember(result);
                    if (result.state === 'installed')
                        setMappingOpen(!community);
                }
                else {
                    await inspect();
                }
            },
        });
    };
    const install = () => app.confirm({
        title: 'Add the TV refresh shortcut?',
        description: `Register ${key} in Plasma so you can refresh the TV again without reconnecting the controller. This creates the keyboard shortcut; the Xbox/Guide/Home + X assignment is completed in Steam.`,
        button: 'Install desktop shortcut',
        onConfirm: async () => {
            inspection.current++;
            setLoading(false);
            onStart?.();
            const result = await app.run('shortcut_install', { key, confirm: true }, 'Install TV refresh shortcut');
            if (result)
                remember(result);
        },
    });
    const offerLayout = key === COMMUNITY_KEY;
    const disabled = !app.canChange ||
        loading ||
        (data !== null && !['available', 'installed'].includes(text(data.state)));
    const content = (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("p", { children: "Hold your controller\u2019s center button (Xbox/Guide/Home) and tap X to refresh the TV again without reconnecting. The first Guide tap after connecting still works on its own with the default helper." }), !compact && (jsxRuntimeExports.jsx("p", { className: "subtle", children: "Using a PudgyPad Pro 3 layout? Skip this step. Home + X already refreshes the TV." })), jsxRuntimeExports.jsx("p", { className: "subtle", children: "Keep the PC awake. By default, the shortcut turns all screens off for two seconds and back on. HDMI audio can briefly pause." }), jsxRuntimeExports.jsxs("p", { className: "subtle", children: [jsxRuntimeExports.jsx("strong", { children: "Want to switch TV inputs?" }), " Optional HDMI Slap requires a separate Pulse-Eight USB-CEC adapter. In a terminal, run ", jsxRuntimeExports.jsx("code", { children: "pudgypad cec status" }), " to check requirements and ", jsxRuntimeExports.jsx("code", { children: "pudgypad cec setup" }), " to try it. Only enable it if the TV switches to the PC."] }), jsxRuntimeExports.jsxs("div", { className: "shortcut-layout", children: [jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsx("span", { children: "Keyboard shortcut" }), jsxRuntimeExports.jsx("select", { value: key, disabled: loading || data?.state === 'installed', onChange: (event) => {
                                    setKey(event.target.value);
                                    setData(null);
                                }, children: Array.from('ABCDEFGHIJKLMNOPQRSTUVWXYZ').map((letter) => (jsxRuntimeExports.jsxs("option", { value: `Ctrl+Alt+Shift+${letter}`, children: ["Ctrl + Alt + Shift + ", letter] }, letter))) })] }), jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: loading || !app.canChange, onClick: () => {
                            void inspect();
                        }, children: loading ? 'Checking…' : 'Check again' })] }), data && (jsxRuntimeExports.jsx(Notice, { tone: (data.state === 'installed' || data.state === 'available') &&
                    data.steam_requested !== false
                    ? 'info'
                    : 'warning', children: text(data.message) })), offerLayout ? (jsxRuntimeExports.jsxs("p", { children: ["The ", jsxRuntimeExports.jsx("strong", { children: "PudgyPad community layout" }), " maps Guide + X to the default keys. Enable Guide Button Chords in Steam Settings \u2192 Controller. Save your current Guide Button Chord Layout first. Applying the preset in Steam replaces all its chords. To keep your other chords, choose ", jsxRuntimeExports.jsx("strong", { children: "Set up manually" }), "."] })) : (jsxRuntimeExports.jsx("p", { className: "subtle", children: "The community layout uses R. Map your chosen letter manually in Steam." })), jsxRuntimeExports.jsxs("div", { className: "button-row", children: [offerLayout && (jsxRuntimeExports.jsx("button", { className: "button primary", disabled: disabled, onClick: () => void prepare('community'), children: "Open PudgyPad layout in Steam" })), jsxRuntimeExports.jsx("button", { className: offerLayout ? 'button secondary' : 'button primary', disabled: disabled, onClick: () => void prepare('manual'), children: offerLayout
                            ? 'Set up manually'
                            : data?.steam_requested === false
                                ? 'Try opening Steam again'
                                : data?.state === 'installed'
                                    ? 'Open Steam to map Xbox/Guide/Home + X'
                                    : 'Prepare shortcut & open Steam' })] }), data?.state === 'installed' && (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsxs("p", { children: [jsxRuntimeExports.jsx("strong", { children: "Desktop shortcut ready." }), " Remove it before choosing another key."] }), jsxRuntimeExports.jsxs("details", { className: "details", children: [jsxRuntimeExports.jsx("summary", { children: "Test shortcut" }), jsxRuntimeExports.jsxs("p", { children: ["Keep the PC awake. Press ", jsxRuntimeExports.jsx("kbd", { children: key.split('+').join(' + ') }), " on the keyboard. Once the picture returns, hold Xbox/Guide/Home and tap X with Steam running. Check that the same TV action happens once and audio returns.", compact && ' Record the result under Controller shortcut in Test & finish.'] }), jsxRuntimeExports.jsxs("p", { children: ["If only the keyboard works, turn on", ' ', jsxRuntimeExports.jsx("strong", { children: "Enable Guide Button Chords for controllers" }), " in Steam Settings \u2192 Controller. Check the layout for the connected controller or use the manual steps below."] })] })] })), jsxRuntimeExports.jsxs("details", { className: "details steam-mapping", open: mappingOpen, onToggle: (event) => setMappingOpen(event.currentTarget.open), children: [jsxRuntimeExports.jsx("summary", { children: "Manual setup in Steam" }), jsxRuntimeExports.jsxs("p", { children: ["After preparing the desktop shortcut above, map Xbox/Guide/Home + X to", ' ', jsxRuntimeExports.jsx("kbd", { children: key.split('+').join(' + ') }), " in Steam. If you stop here, the installed keyboard shortcut still works by itself."] }), jsxRuntimeExports.jsxs("ol", { children: [jsxRuntimeExports.jsxs("li", { children: ["In Steam Settings, choose ", jsxRuntimeExports.jsx("strong", { children: "Controller" }), " and scroll down.", jsxRuntimeExports.jsx("img", { src: "/assets/steam-controller.webp", alt: "Steam Settings with Controller selected in the sidebar", loading: "lazy", width: "100%" })] }), jsxRuntimeExports.jsxs("li", { children: ["Turn on ", jsxRuntimeExports.jsx("strong", { children: "Enable Guide Button Chords for controllers" }), ". Under Non-Game Controller Layouts, choose ", jsxRuntimeExports.jsx("strong", { children: "Edit" }), " beside Guide Button Chord Layout.", jsxRuntimeExports.jsx("img", { src: "/assets/steam-chords.webp", alt: "Guide Button Chords enabled and Edit beside Guide Button Chord Layout", loading: "lazy", width: "100%" })] }), jsxRuntimeExports.jsxs("li", { children: ["Open ", jsxRuntimeExports.jsx("strong", { children: "Edit Layout \u2192 Buttons" }), ". Check X first. If you want to keep its action, use an unused button instead. Choose Keyboard \u2192 Right Shift for Command 1."] }), jsxRuntimeExports.jsxs("li", { children: ["Open the gear beside Command 1. Choose ", jsxRuntimeExports.jsx("strong", { children: "Add sub command" }), " directly below Add extra command. Select the new row and choose Keyboard \u2192 Alt.", jsxRuntimeExports.jsx("img", { src: "/assets/steam-menu.webp", alt: "X gear menu with Add sub command directly below Add extra command", loading: "lazy", width: "100%" })] }), jsxRuntimeExports.jsxs("li", { children: ["Return to the same gear twice more. Add Control, then ", jsxRuntimeExports.jsx("kbd", { children: key.slice(-1) }), ". If Right Shift disappears, restore it and select the new row. Leave Cycle Commands off. Expand X and check for one Command 1 and three indented Sub Command rows. The example shows R. Use the letter shown above for your shortcut.", jsxRuntimeExports.jsx("img", { src: "/assets/steam-binding.webp", alt: "X expanded with Right Shift, Alt, Control and R under Command 1", loading: "lazy", width: "100%" })] }), jsxRuntimeExports.jsxs("li", { children: ["This refreshes the picture after the PC wakes. Set up USB wake separately. Save the layout. With Steam running, hold ", jsxRuntimeExports.jsx("strong", { children: "Xbox/Guide/Home" }), " and tap", ' ', jsxRuntimeExports.jsx("strong", { children: "X" }), " (or your chosen button), then record whether the TV picture recovered in the setup wizard."] })] }), jsxRuntimeExports.jsx("p", { children: "PudgyPad prepares the desktop shortcut. Assigning and saving the controller buttons is a separate step in Steam. Steam\u2019s wording and available controls may vary by installation and controller." })] }), jsxRuntimeExports.jsxs("details", { className: "details", children: [jsxRuntimeExports.jsx("summary", { children: "Desktop shortcut options" }), jsxRuntimeExports.jsx("p", { children: "Set up the keyboard shortcut on its own, or remove PudgyPad\u2019s desktop assignment." }), jsxRuntimeExports.jsxs("div", { className: "button-row", children: [jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !app.canChange || loading || !data || data.state !== 'available', onClick: install, children: "Install desktop shortcut" }), data?.state === 'installed' && (jsxRuntimeExports.jsx("button", { className: "text-button danger-text", disabled: !app.canChange || loading, onClick: () => app.confirm({
                                    title: 'Remove the TV refresh shortcut?',
                                    description: 'Remove PudgyPad’s managed Plasma shortcut. Any Steam Input chord you assigned remains yours to edit in Steam.',
                                    button: 'Remove shortcut',
                                    onConfirm: async () => {
                                        inspection.current++;
                                        setLoading(false);
                                        onStart?.();
                                        const result = await app.run('shortcut_remove', { confirm: true }, 'Remove TV refresh shortcut');
                                        if (result) {
                                            remember(result);
                                            setMappingOpen(false);
                                        }
                                    },
                                }), children: "Remove shortcut" }))] })] })] }));
    return compact ? (jsxRuntimeExports.jsxs("details", { className: "details shortcut-section", onToggle: (event) => {
            if (event.target === event.currentTarget && event.currentTarget.open && !data && !loading)
                void inspect();
        }, children: [jsxRuntimeExports.jsx("summary", { children: "Optional: repeat TV refresh with Xbox/Guide/Home + X" }), content] })) : (jsxRuntimeExports.jsxs("section", { className: "panel shortcut-section", children: [jsxRuntimeExports.jsx("h2", { children: "TV refresh shortcut" }), content] }));
}
function BluetoothPanel(props) {
    return (jsxRuntimeExports.jsx("section", { className: "bluetooth-pairing", "aria-label": "Bluetooth pairing", children: jsxRuntimeExports.jsx(BluetoothPairing, { wizard: props }) }));
}
function BluetoothPairing({ wizard }) {
    const app = useApp(), [data, setData] = reactExports.useState(null), [choice, setChoice] = reactExports.useState(wizard?.initialAdapter || ''), [loading, setLoading] = reactExports.useState(true), [scanned, setScanned] = reactExports.useState(false), [trust, setTrust] = reactExports.useState(false);
    const generation = reactExports.useRef(0), reported = reactExports.useRef(null);
    const read = reactExports.useCallback(async (radio) => {
        const request = ++generation.current;
        setLoading(true);
        setScanned(false);
        try {
            const result = await app.client.read('bluetooth_devices', radio ? { adapter: radio } : {});
            if (request !== generation.current)
                return;
            setData(result);
            // Never silently switch radios if the chosen one disappears.
            setChoice((current) => current ||
                result.adapters.find((item) => item.is_default)?.adapter ||
                result.adapters[0]?.adapter ||
                '');
        }
        catch (error) {
            if (request !== generation.current)
                return;
            setData(null);
            app.report(error);
        }
        finally {
            if (request === generation.current)
                setLoading(false);
        }
    }, [app.client, app.report]);
    reactExports.useEffect(() => {
        void read();
        return () => {
            generation.current++;
        };
    }, [read]);
    const selectedAdapter = data?.adapters.find((item) => item.adapter === choice);
    const adapter = selectedAdapter?.adapter || '';
    reactExports.useEffect(() => {
        if (!wizard || (loading && !data) || reported.current === adapter)
            return;
        reported.current = adapter;
        wizard.onAdapterChange(adapter);
    }, [adapter, data, loading, wizard]);
    const busy = loading || app.connection.pending.length > 0;
    const powerOn = () => {
        if (!selectedAdapter || selectedAdapter.powered)
            return;
        const request = generation.current;
        const { address, name } = selectedAdapter;
        app.confirm({
            title: 'Turn on Bluetooth?',
            description: 'Other paired devices may reconnect. You can turn this radio off in desktop Bluetooth settings.',
            summary: [name, adapter, address].filter(Boolean).join(' · '),
            button: 'Turn on Bluetooth',
            onConfirm: async () => {
                if (generation.current !== request)
                    return;
                await app.run('bluetooth_power_on', { adapter, address, confirm: true }, 'Turn on Bluetooth');
                if (generation.current === request)
                    await Promise.all([read(), wizard?.onRefresh?.()]);
            },
        });
    };
    const scan = async () => {
        const request = ++generation.current;
        const result = await app.run('bluetooth_scan', { adapter, seconds: 10 }, 'Look for Bluetooth controllers');
        if (result && request === generation.current) {
            setData(result);
            setScanned(true);
        }
    };
    const connect = (device) => {
        const pair = !device.paired;
        const request = generation.current;
        app.confirm({
            title: `${pair ? 'Pair' : device.connected ? 'Update trust for' : 'Connect'} ${deviceName(device)}?`,
            description: `${targetLabel(device.target)}. ${pair ? 'Keep the controller in pairing mode and follow any approval shown by your desktop.' : 'Use this exact Bluetooth controller and adapter.'}${trust ? ' Mark it trusted so this PC can reconnect to it.' : ' Its existing trust setting will be kept.'}`,
            button: pair
                ? 'Pair & connect'
                : device.connected
                    ? 'Apply trust choice'
                    : 'Connect controller',
            onConfirm: async () => {
                if (request !== generation.current)
                    return;
                const result = await app.run('bluetooth_connect', { adapter, address: device.address, pair, trust, confirm: true }, pair ? 'Pair Bluetooth controller' : 'Connect Bluetooth controller');
                if (!result || request !== generation.current)
                    return;
                const connected = result.device;
                if (!connected?.paired ||
                    !connected.connected ||
                    targetKey(connected.target) !== targetKey(device.target)) {
                    app.report(new Error('Could not confirm this controller on the selected adapter. Refresh Bluetooth and try again.'));
                    return;
                }
                if (wizard) {
                    setTrust(false);
                    await Promise.all([read(adapter), wizard.onConnected(connected.target)]);
                }
                else {
                    app.setTarget(connected.target);
                    await read(adapter);
                }
            },
        });
    };
    const refresh = (jsxRuntimeExports.jsxs("button", { className: "button secondary", disabled: busy, onClick: () => {
            void read();
            void wizard?.onRefresh?.();
        }, children: [jsxRuntimeExports.jsx(Icon, { name: "refresh" }), wizard ? 'Refresh Bluetooth' : 'Refresh'] }));
    // Guided setup shows connected gamepads separately after Linux verifies the input type.
    const devices = data?.devices.filter((device) => device.adapter === adapter &&
        (!wizard || !device.connected || !device.paired || (trust && !device.trusted)));
    return (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [!wizard && (jsxRuntimeExports.jsx(Heading, { eyebrow: "A LITTLE LESS CABLE", title: "Go wireless.", actions: refresh, children: "Put your controller in pairing mode, look for it below, and pair the exact device you recognize." })), jsxRuntimeExports.jsxs("div", { className: "bluetooth-toolbar panel", children: [jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsx("span", { children: "Bluetooth adapter" }), jsxRuntimeExports.jsxs("select", { "aria-label": "Bluetooth adapter", value: adapter, onChange: (event) => {
                                    const radio = event.target.value;
                                    setChoice(radio);
                                    setTrust(false);
                                    void read(radio);
                                }, disabled: busy || !data?.adapters.length, children: [jsxRuntimeExports.jsx("option", { value: "", disabled: true, children: "Choose an adapter" }), data?.adapters.map((item) => (jsxRuntimeExports.jsxs("option", { value: item.adapter, children: [item.name ? item.name + ' · ' : '', item.adapter, item.is_default ? ' · default' : ''] }, item.adapter)))] }), selectedAdapter?.usb_port && selectedAdapter.usb_id && (jsxRuntimeExports.jsxs("small", { children: ["USB ", selectedAdapter.usb_port, " \u00B7 ", selectedAdapter.usb_id] }))] }), jsxRuntimeExports.jsxs("div", { children: [selectedAdapter && (jsxRuntimeExports.jsx("span", { className: `badge ${selectedAdapter.powered ? 'good' : 'warn'}`, children: selectedAdapter.powered ? 'Bluetooth is on' : 'Bluetooth is off' })), selectedAdapter && !selectedAdapter.powered ? (jsxRuntimeExports.jsxs("button", { className: "button primary", disabled: busy || !app.canChange, onClick: powerOn, children: [jsxRuntimeExports.jsx(Icon, { name: "power" }), " Turn on Bluetooth"] })) : (jsxRuntimeExports.jsxs("button", { className: "button primary", disabled: busy || !app.canChange || !selectedAdapter?.powered || !selectedAdapter.is_default, onClick: () => {
                                    void scan();
                                }, children: [jsxRuntimeExports.jsx(Icon, { name: "search" }), "Look for controllers"] }))] }), wizard && refresh] }), !loading && !selectedAdapter && (jsxRuntimeExports.jsxs(Notice, { tone: "warning", children: [!data
                        ? 'Could not read Bluetooth devices.'
                        : data.adapters.length
                            ? 'That adapter is unavailable. Choose another adapter or reconnect it.'
                            : 'No Bluetooth adapter found.', ' ', "Check Bluetooth in desktop settings or open Help & recovery, then refresh."] })), selectedAdapter && !selectedAdapter.is_default && (jsxRuntimeExports.jsx(Notice, { children: "To scan or start a new connection on this radio, make it the default in your desktop\u2019s Bluetooth settings first. Connected devices on this radio can still be managed." })), wizard && selectedAdapter?.powered && selectedAdapter.is_default && (jsxRuntimeExports.jsxs("p", { className: "subtle", children: [wizard.modelId === 'nso-n64'
                        ? 'To pair your N64 controller, unplug its 8BitDo receiver if connected. Hold SYNC until the player lights flash.'
                        : 'To pair a new controller, put it in Bluetooth pairing mode.', ' ', "Choose ", jsxRuntimeExports.jsx("strong", { children: "Look for controllers" }), " and check the address before pairing."] })), (!wizard || selectedAdapter?.powered) && (jsxRuntimeExports.jsxs("label", { className: "check-field", children: [jsxRuntimeExports.jsx("input", { type: "checkbox", disabled: busy, checked: trust, onChange: (event) => setTrust(event.target.checked) }), jsxRuntimeExports.jsxs("span", { children: ["Trust the controller I choose", jsxRuntimeExports.jsx("small", { children: "Allow this PC to reconnect to it later. Only select devices you recognize." })] })] })), loading ? (jsxRuntimeExports.jsx(Loader, { label: "Reading Bluetooth devices\u2026" })) : devices?.length ? (jsxRuntimeExports.jsx("div", { className: "bluetooth-devices", children: devices.map((device) => (jsxRuntimeExports.jsxs("article", { className: "panel bluetooth-device", children: [jsxRuntimeExports.jsx("div", { className: "device-icon", children: jsxRuntimeExports.jsx(Icon, { name: "bluetooth" }) }), jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("h2", { children: deviceName(device) }), jsxRuntimeExports.jsxs("p", { className: "subtle", children: [device.address, " \u00B7 ", device.adapter] }), jsxRuntimeExports.jsxs("div", { className: "badge-row", children: [jsxRuntimeExports.jsx("span", { className: `badge ${device.connected ? 'good' : ''}`, children: device.connected ? 'Connected' : device.paired ? 'Paired' : 'Nearby' }), device.trusted && jsxRuntimeExports.jsx("span", { className: "badge", children: "Trusted" })] })] }), jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: busy ||
                                !app.canChange ||
                                !selectedAdapter?.powered ||
                                ((!device.connected || !device.paired) && !selectedAdapter.is_default) ||
                                (device.connected && device.paired && (!trust || device.trusted)), onClick: () => connect(device), children: !device.paired ? 'Pair & connect' : device.connected ? 'Trust device' : 'Connect' })] }, targetKey(device.target)))) })) : !wizard ? (jsxRuntimeExports.jsx(Empty, { icon: "bluetooth", title: "Ready when your controller is.", children: "Turn on pairing mode, then choose Look for controllers. If no adapter is available, open Help & recovery to check the Bluetooth tools." })) : scanned && !data?.devices.length ? (jsxRuntimeExports.jsx(Notice, { children: "No devices found. Restart pairing mode and look for controllers again." })) : null] }));
}
function BluetoothPage() {
    const app = useApp();
    return (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx(BluetoothPairing, {}), jsxRuntimeExports.jsxs("div", { className: "panel next-step", children: [jsxRuntimeExports.jsx(Icon, { name: "controller" }), jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("h2", { children: "Connected? Give it a home." }), jsxRuntimeExports.jsx("p", { children: "Add a controller label, then choose its Bluetooth connection in guided setup." })] }), jsxRuntimeExports.jsxs("button", { className: "button primary", onClick: () => app.navigate('setup', null), children: ["Set up a controller ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] })] }), jsxRuntimeExports.jsxs("details", { className: "details", children: [jsxRuntimeExports.jsx("summary", { children: "Pairing tips" }), jsxRuntimeExports.jsx("p", { children: "Check the mode switch and the pairing instructions printed for your exact controller. Models can expose different input modes; a familiar name alone does not establish gamepad or wake support. If another device is already connected to it, disconnect that device before pairing here." }), jsxRuntimeExports.jsx("p", { children: "The browser page does not speak to Bluetooth hardware directly. Your PC\u2019s existing Bluetooth service owns pairing, and any authorization prompt appears on the desktop." })] })] }));
}
function HistoryPage() {
    const app = useApp(), [data, setData] = reactExports.useState(null), [loading, setLoading] = reactExports.useState(false);
    const generation = reactExports.useRef(0), currentTarget = reactExports.useRef(targetKey(app.target));
    currentTarget.current = targetKey(app.target);
    const load = reactExports.useCallback(async () => {
        const request = ++generation.current, key = targetKey(app.target);
        if (!app.target) {
            setData(null);
            setLoading(false);
            return;
        }
        setLoading(true);
        setData(null);
        try {
            const result = await app.client.read('verification_history', {
                target: app.target,
            });
            if (generation.current === request && currentTarget.current === key)
                setData(result);
        }
        catch (error) {
            if (generation.current === request && currentTarget.current === key)
                app.report(error);
        }
        finally {
            if (generation.current === request && currentTarget.current === key)
                setLoading(false);
        }
    }, [app.target, app.client, app.report]);
    reactExports.useEffect(() => {
        void load();
    }, [load]);
    return (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx(Heading, { eyebrow: "WHAT ACTUALLY WORKED", title: "Your test history.", actions: jsxRuntimeExports.jsxs("button", { className: "button secondary", disabled: !app.target || loading, onClick: () => {
                        void load();
                    }, children: [jsxRuntimeExports.jsx(Icon, { name: "refresh" }), "Refresh context"] }), children: "Dated observations for one connection at a time. If relevant settings or system context change, earlier results ask for a recheck." }), jsxRuntimeExports.jsxs("div", { className: "panel history-selector", children: [jsxRuntimeExports.jsx(SelectTarget, { profiles: app.profiles.profiles, target: app.target, onChange: app.setTarget }), app.target && (jsxRuntimeExports.jsxs("button", { className: "button secondary", onClick: () => {
                            void exportReport(app.client, app.target)
                                .then(() => app.message('Your report was downloaded. Review it before sharing; nothing was uploaded.'))
                                .catch(app.report);
                        }, children: [jsxRuntimeExports.jsx(Icon, { name: "download" }), "Download support report"] }))] }), loading ? (jsxRuntimeExports.jsx(Loader, { label: "Checking recorded results against this setup\u2026" })) : !app.target ? (jsxRuntimeExports.jsx(Empty, { icon: "history", title: "Choose a controller to look back.", children: "Link a detected connection in guided setup, then record the results you observe." })) : data?.history.length ? (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsxs("section", { className: "panel", children: [jsxRuntimeExports.jsx("h2", { children: "Latest observations" }), jsxRuntimeExports.jsx("div", { className: "result-grid", children: Object.keys(CHECKS).map((check) => {
                                    const item = data.latest[check];
                                    return (jsxRuntimeExports.jsxs("div", { className: "result-card", children: [jsxRuntimeExports.jsx(Icon, { name: check === 'wake'
                                                    ? 'power'
                                                    : check === 'picture' || check === 'audio'
                                                        ? 'tv'
                                                        : 'controller' }), jsxRuntimeExports.jsx("strong", { children: CHECKS[check] }), jsxRuntimeExports.jsx("span", { className: `badge ${item?.answer === 'yes' && !item.stale ? 'good' : item?.answer === 'no' || item?.stale ? 'warn' : ''}`, children: item?.stale
                                                    ? 'Recheck after changes'
                                                    : item?.answer === 'yes'
                                                        ? 'Worked'
                                                        : item?.answer === 'no'
                                                            ? 'Needs attention'
                                                            : 'Not tested' }), jsxRuntimeExports.jsx("small", { children: dateLabel(item?.date) })] }, check));
                                }) })] }), jsxRuntimeExports.jsxs("section", { className: "panel", children: [jsxRuntimeExports.jsx("h2", { children: "All recorded tests" }), jsxRuntimeExports.jsx(HistoryList, { items: data.history })] })] })) : (jsxRuntimeExports.jsx(Empty, { icon: "history", title: "A clean page for your next test.", children: "No test observations have been saved for this connection yet. Open your controller\u2019s setup to try input, wake, picture, and audio." })), jsxRuntimeExports.jsx(Notice, { title: "A report you control.", children: "The downloaded JSON includes an allowlisted summary for the selected connection. It does not upload itself or include all nearby Bluetooth devices. Review it locally before sharing." })] }));
}
function HelpPage() {
    const app = useApp(), [checks, setChecks] = reactExports.useState(null), [dependencies, setDependencies] = reactExports.useState(null), [power, setPower] = reactExports.useState(null), [decky, setDecky] = reactExports.useState(null), [checkingDecky, setCheckingDecky] = reactExports.useState(false), [loading, setLoading] = reactExports.useState(true), [features, setFeatures] = reactExports.useState(['core', 'usb', 'bluetooth', 'display']);
    const load = reactExports.useCallback(async () => {
        setLoading(true);
        const results = await Promise.allSettled([
            app.client.read('system_checks').then(setChecks),
            app.client.read('power_on').then(setPower),
        ]);
        for (const result of results)
            if (result.status === 'rejected')
                app.report(result.reason);
        setLoading(false);
    }, [app.client, app.report]);
    reactExports.useEffect(() => {
        void load();
    }, [load]);
    const checkDependencies = async () => {
        try {
            setDependencies(await app.client.read('dependencies_check', { features }));
        }
        catch (error) {
            app.report(error);
        }
    };
    const report = checks && object(checks.report) ? checks.report : statusPart(app.status, 'diagnostics');
    const guidance = Array.isArray(report.guidance)
        ? report.guidance.filter((value) => typeof value === 'string')
        : [];
    return (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx(Heading, { eyebrow: "LET\u2019S GET YOU BACK TO PLAY", title: "A little help, right here.", actions: jsxRuntimeExports.jsxs("button", { className: "button secondary", disabled: loading, onClick: () => {
                        void load();
                        void app.refresh();
                    }, children: [jsxRuntimeExports.jsx(Icon, { name: "refresh" }), "Run checks again"] }), children: "Start with the current state. Review a repair before changing anything." }), loading && !checks ? (jsxRuntimeExports.jsx(Loader, { label: "Checking this PC\u2026" })) : (jsxRuntimeExports.jsxs("section", { className: "panel diagnostics", children: [jsxRuntimeExports.jsxs("div", { className: "section-heading", children: [jsxRuntimeExports.jsx("h2", { children: "This PC, at a glance" }), jsxRuntimeExports.jsx("span", { className: "badge", children: "Local checks" })] }), jsxRuntimeExports.jsxs("dl", { className: "system-facts", children: [jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("dt", { children: "System" }), jsxRuntimeExports.jsx("dd", { children: text(report.distribution, 'Unknown') })] }), jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("dt", { children: "Desktop" }), jsxRuntimeExports.jsxs("dd", { children: [text(report.desktop, 'Unknown'), " \u00B7 ", text(report.session, 'unknown')] })] }), jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("dt", { children: "Bluetooth service" }), jsxRuntimeExports.jsx("dd", { children: text(report.bluez, 'Unknown') })] }), jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("dt", { children: "Steam" }), jsxRuntimeExports.jsx("dd", { children: report.native_steam
                                            ? 'Native available'
                                            : report.flatpak_steam
                                                ? 'Flatpak available'
                                                : 'Check installation' })] })] }), guidance.length ? (jsxRuntimeExports.jsx("div", { className: "guidance-list", children: guidance.map((item) => (jsxRuntimeExports.jsx(Notice, { children: item }, item))) })) : (jsxRuntimeExports.jsx("p", { className: "subtle", children: "No additional guidance was returned. Confirm hardware behavior with a real test." })), jsxRuntimeExports.jsx(Details, { title: "Detailed local diagnostics", value: report })] })), jsxRuntimeExports.jsxs("section", { className: "panel dependencies", children: [jsxRuntimeExports.jsx("h2", { children: "Check the tools this PC needs" }), jsxRuntimeExports.jsx("p", { children: "Choose the features you use. PudgyPad will show missing packages and supported installation steps before asking for administrator approval." }), jsxRuntimeExports.jsxs("fieldset", { className: "feature-choices", children: [jsxRuntimeExports.jsx("legend", { children: "Features to check" }), [
                                { value: 'core', label: 'Background helpers' },
                                { value: 'usb', label: 'USB controllers' },
                                { value: 'bluetooth', label: 'Bluetooth' },
                                { value: 'display', label: 'Plasma TV tools' },
                            ].map((feature) => (jsxRuntimeExports.jsxs("label", { className: "check-field", children: [jsxRuntimeExports.jsx("input", { type: "checkbox", checked: features.includes(feature.value), onChange: (event) => {
                                            setFeatures(event.target.checked
                                                ? [...features, feature.value]
                                                : features.filter((item) => item !== feature.value));
                                            setDependencies(null);
                                        } }), jsxRuntimeExports.jsx("span", { children: feature.label })] }, feature.value)))] }), jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !features.length, onClick: () => {
                            void checkDependencies();
                        }, children: "Check selected tools" }), dependencies && (jsxRuntimeExports.jsxs("div", { className: "dependency-result", children: [jsxRuntimeExports.jsx(Notice, { tone: dependencies.ready ? 'success' : 'info', title: dependencies.ready ? 'These tools are available.' : 'Review the missing tools.', children: dependencies.summary }), !dependencies.ready && dependencies.can_install && (jsxRuntimeExports.jsx("button", { className: "button primary", disabled: !app.canChange, onClick: () => app.confirm({
                                    title: 'Install the reviewed tools?',
                                    description: 'Your desktop may ask for administrator approval. Package choices are rechecked against the current PC before installation.',
                                    summary: dependencies.summary,
                                    button: 'Install reviewed tools',
                                    onConfirm: async () => {
                                        const result = await app.run('dependencies_install', {
                                            features: dependencies.features || features,
                                            review: dependencies.review,
                                            confirm: true,
                                        }, 'Install missing tools');
                                        if (result) {
                                            setDependencies(result);
                                            await load();
                                        }
                                    },
                                }), children: "Review & install tools" }))] }))] }), jsxRuntimeExports.jsx(AutomationControls, {}), jsxRuntimeExports.jsxs("section", { className: "panel troubleshooting", children: [jsxRuntimeExports.jsx("h2", { children: "Common questions" }), jsxRuntimeExports.jsxs("details", { open: true, children: [jsxRuntimeExports.jsx("summary", { children: "The controller appears, but buttons do nothing." }), jsxRuntimeExports.jsx("p", { children: "Check the model\u2019s mode switch, turn the controller on, and verify its exact connection in My controllers. A receiver can be present before controller input is available. Test in Steam and record the observed input result separately from USB detection." }), jsxRuntimeExports.jsxs("button", { className: "text-button", onClick: () => app.navigate('controllers'), children: ["Open my controllers ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] })] }), jsxRuntimeExports.jsxs("details", { children: [jsxRuntimeExports.jsx("summary", { children: "Can I set up my controller over RDP or SSH?" }), jsxRuntimeExports.jsx("p", { children: "Use the TV or monitor you\u2019ll play on for setup and testing. Remote Desktop (RDP) can leave the PC at the sign-in screen, which may have control of the gamepad. An SSH session may also lack access. If you see \u201CPermission denied,\u201D unlock your desktop at the PC, reopen PudgyPad there and select the receiver again." })] }), jsxRuntimeExports.jsxs("details", { children: [jsxRuntimeExports.jsx("summary", { children: "The PC wakes, but the TV stays black." }), jsxRuntimeExports.jsx("p", { children: "Wake, picture, and audio are separate tests. Check that the TV is on the correct input, then try a reviewed display refresh from your controller\u2019s setup. Automatic TV refresh requires the supported Plasma Wayland session and display tools. Inspect the saved routine before trying advanced display mode changes." }), jsxRuntimeExports.jsxs("button", { className: "text-button", onClick: () => app.navigate('settings'), children: ["Review display preferences ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] })] }), jsxRuntimeExports.jsxs("details", { children: [jsxRuntimeExports.jsx("summary", { children: "Steam opens twice after wake." }), jsxRuntimeExports.jsx("p", { children: "Another existing Steam sleep hook may also open Big Picture. Review the local diagnostics and choose one source for that action. Turn off PudgyPad\u2019s Open Steam Big Picture preference if your existing hook already handles it." })] }), jsxRuntimeExports.jsxs("details", { children: [jsxRuntimeExports.jsx("summary", { children: "The page disconnects or an action is interrupted." }), jsxRuntimeExports.jsx("p", { children: "Reopen PudgyPad from the desktop launcher. The page checks saved request IDs and never automatically repeats a change. If a result remains unknown, inspect the actual current state and acknowledge the request before deliberately starting another action." }), jsxRuntimeExports.jsx("p", { children: "If the page reports an unreadable saved request ID, preserve the current setup and use the browser\u2019s site-data tools for this local PudgyPad address only. After reviewing that no operation is still running, clear the damaged local site data and reopen the launcher. Clearing data is not a way to cancel a running action." })] }), jsxRuntimeExports.jsxs("details", { children: [jsxRuntimeExports.jsx("summary", { children: "How do I move around the app?" }), jsxRuntimeExports.jsx("p", { children: "Choose Size at the top for a larger interface. Tab and arrow keys move between controls; Enter activates them. A connected standard-mapped gamepad can use the D-pad or left stick to move, A to choose, and B to go back. Press a controller button while this page is active if the browser has not exposed it yet. Keyboard and pointer controls remain available." })] }), jsxRuntimeExports.jsxs("details", { children: [jsxRuntimeExports.jsx("summary", { children: "Can I close this tab?" }), jsxRuntimeExports.jsx("p", { children: "Yes. Applied settings, device labels, and test history belong to the local app. Background helpers do not depend on the page staying open. A submitted change keeps its own request ID; reopen the app to check its outcome." })] })] }), jsxRuntimeExports.jsx(WakeResearch, {}), jsxRuntimeExports.jsxs("section", { className: "panel", children: [jsxRuntimeExports.jsx("h2", { children: "Starting the PC from full shutdown" }), jsxRuntimeExports.jsx("p", { children: "Sleep wake and power-on from shutdown are different capabilities. Motherboard firmware, USB standby power, and the connection determine what can work." }), power && (jsxRuntimeExports.jsx(Details, { title: "Read this PC\u2019s motherboard guidance", value: text(power.guidance) || humanSummary(power) })), jsxRuntimeExports.jsx("p", { className: "subtle", children: "PudgyPad reports guidance and does not change firmware settings. A software check cannot establish physical shutdown wake." })] }), jsxRuntimeExports.jsxs("section", { className: "panel", children: [jsxRuntimeExports.jsx("h2", { children: "Optional: Decky companion" }), jsxRuntimeExports.jsx("p", { children: "Check an existing Decky Loader and PudgyPad plugin installation when you use that companion. This optional check is separate from your controller setup." }), jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: checkingDecky, onClick: async () => {
                            setCheckingDecky(true);
                            try {
                                setDecky(await app.client.read('decky_check'));
                            }
                            catch (error) {
                                app.report(error);
                            }
                            finally {
                                setCheckingDecky(false);
                            }
                        }, children: checkingDecky ? 'Checking Decky…' : 'Check Decky' }), decky && (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx(Notice, { children: text(decky.summary) }), jsxRuntimeExports.jsx(Details, { title: "Optional companion details", value: decky.report })] }))] }), jsxRuntimeExports.jsxs("section", { className: "panel", children: [jsxRuntimeExports.jsx("h2", { children: "Share a focused support report" }), jsxRuntimeExports.jsx("p", { children: "Choose a controller to export its allowed diagnostic fields and recorded observations. Review the JSON before sharing it with anyone." }), jsxRuntimeExports.jsx(SelectTarget, { profiles: app.profiles.profiles, target: app.target, onChange: app.setTarget }), jsxRuntimeExports.jsxs("button", { className: "button secondary", disabled: !app.target, onClick: () => {
                            if (app.target)
                                void exportReport(app.client, app.target)
                                    .then(() => app.message('Report downloaded locally. Nothing was uploaded.'))
                                    .catch(app.report);
                        }, children: [jsxRuntimeExports.jsx(Icon, { name: "download" }), "Download support report"] })] })] }));
}

const steps = ['Your controller', 'Connect', 'USB wake', 'TV & Steam', 'Test & finish'];
const hubWarning = 'Other devices on this hub could wake the PC. This setting persists across reboots, even with the receiver unplugged.';
const noHome = (id) => ['nso-nes', 'nso-famicom', 'nso-snes', 'nso-sfc'].includes(id);
const viaAdapter = (path) => path === 'adapter' || path === 'adapter2';
const matchesPath = (path, target) => !target || path === 'auto' || (path === 'bluetooth') === (target.kind === 'bluetooth');
const pairNames = {
    off: 'Off',
    'start-select': 'Start + Select',
    'select-b': 'Select + B (east)',
    'select-a': 'Select + A (south)',
};
const noShortcuts = { steam: 'off', refresh: 'off', sleep: 'off' };
// These are entry points, never a list of releases or a firmware match.
const onlineModels = new Set([
    'pro-3', 'lite-2', 'sn30-pro', 'ultimate-2-bluetooth',
    'ultimate-2-wireless', 'ultimate-2c-wired', 'ultimate-2c-wireless',
]);
function FirmwarePanel({ profile }) {
    const { client, catalog, profiles } = useApp();
    const [result, setResult] = reactExports.useState(null);
    const [checking, setChecking] = reactExports.useState(false);
    const [error, setError] = reactExports.useState(false);
    const model = catalog?.controllers.find((item) => item.id === profile.model_id);
    const ownPad = model?.name.startsWith('8BitDo ');
    const path = profile.connection_type || 'auto';
    const adapter = viaAdapter(path);
    const usb = profile.binding?.kind === 'usb';
    const radio = profile.binding?.kind === 'bluetooth';
    const linked = profiles.profiles.find((item) => item.id === profile.id);
    const saved = linked && targetKey(linked.binding) === targetKey(profile.binding) &&
        linked.model_id === profile.model_id && (linked.connection_type || 'auto') === path;
    const component = radio ? 'Controller' : adapter ? connectionNames[path]
        : path === 'receiver' ? '2.4 GHz receiver' : path === 'wired' ? 'Wired device' : 'USB device';
    const online = onlineModels.has(profile.model_id);
    const xbox = profile.model_id === 'ultimate-3-mode';
    const nintendo = profile.model_id.startsWith('nso-') || profile.model_id === 'switch-pro';
    async function check() {
        setResult(null);
        setError(false);
        setChecking(true);
        try {
            const reading = await client.read('firmware_check', {
                id: profile.id, revision: profiles.revision,
            });
            setResult(reading);
        }
        catch {
            setError(true);
        }
        finally {
            setChecking(false);
        }
    }
    return (jsxRuntimeExports.jsxs("details", { className: "details firmware", children: [jsxRuntimeExports.jsx("summary", { children: "Firmware & updates" }), profile.binding && saved ? (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsxs("p", { className: "firmware-device", children: [jsxRuntimeExports.jsx("strong", { children: component }), profile.binding.kind === 'usb' && jsxRuntimeExports.jsxs("span", { children: ["USB ", profile.binding.port] })] }), usb && path !== 'wired' && (jsxRuntimeExports.jsx("p", { children: "A USB check can only read the plugged-in device. A wireless controller has its own firmware." })), jsxRuntimeExports.jsx("button", { className: "button secondary small", type: "button", disabled: checking, onClick: check, children: checking ? 'Checking…' : 'Check firmware version' }), jsxRuntimeExports.jsxs("div", { role: "status", "aria-live": "polite", children: [result?.status === 'reported' && (jsxRuntimeExports.jsxs("p", { className: "firmware-result", children: [jsxRuntimeExports.jsxs("strong", { children: [component, " firmware ", result.version] }), jsxRuntimeExports.jsxs("span", { children: ["Reported by ", result.source === 'fwupd' ? 'fwupd' : 'Bluetooth'] })] })), result?.status === 'ambiguous' && jsxRuntimeExports.jsx("p", { children: "More than one matching USB device. Leave only the one you want to check connected and try again." }), result?.status === 'disconnected' && jsxRuntimeExports.jsx("p", { children: "Reconnect the saved USB device to the same port and check again." }), result?.status === 'changed' && jsxRuntimeExports.jsx("p", { children: "The USB connection changed during the check. Try again." }), result?.status === 'unavailable' && (jsxRuntimeExports.jsxs("p", { children: ["Version unavailable on this connection. ", radio && 'Make sure the controller is connected. ', "Check with the manufacturer\u2019s updater."] })), (error || result?.status === 'unlinked') && jsxRuntimeExports.jsx("p", { children: "Couldn\u2019t check this device. Refresh PudgyPad and reopen the controller." })] })] })) : (jsxRuntimeExports.jsx("p", { children: profile.binding ? 'Refresh PudgyPad to check the saved connection.' : 'Link a connection to check its version here.' })), ownPad && model && (jsxRuntimeExports.jsxs("section", { children: [jsxRuntimeExports.jsx("h3", { children: model.name }), online ? (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("p", { children: "Open in Chrome or Chromium and choose your exact model. Connect the controller by USB. If a receiver is listed, check it separately." }), jsxRuntimeExports.jsx("a", { href: "https://web.8bitdo.com/", target: "_blank", rel: "noopener noreferrer", children: "Open 8BitDo web updater \u2197" })] })) : (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [xbox && jsxRuntimeExports.jsx("p", { children: "Choose your exact edition in Ultimate Software X. The Rare 40th Anniversary edition has its own firmware." }), jsxRuntimeExports.jsxs("a", { href: "https://app.8bitdo.com/", target: "_blank", rel: "noopener noreferrer", children: [xbox ? 'Find Ultimate Software X' : 'Find your model’s 8BitDo software', " \u2197"] })] }))] })), adapter && (jsxRuntimeExports.jsxs("section", { children: [jsxRuntimeExports.jsx("h3", { children: connectionNames[path] }), jsxRuntimeExports.jsx("p", { children: "Update the adapter separately using 8BitDo\u2019s Upgrade Tool on Windows or macOS." }), jsxRuntimeExports.jsx("a", { href: "https://support.8bitdo.com/firmware-updater.html", target: "_blank", rel: "noopener noreferrer", children: "Get 8BitDo Upgrade Tool \u2197" })] })), nintendo && (jsxRuntimeExports.jsxs("section", { children: [jsxRuntimeExports.jsx("h3", { children: "Nintendo controller" }), jsxRuntimeExports.jsx("p", { children: "Check controller updates on the compatible Nintendo console." })] })), !(ownPad || nintendo) && jsxRuntimeExports.jsx("p", { children: "Use the controller manufacturer\u2019s updater for the controller itself." }), (ownPad || adapter) && (jsxRuntimeExports.jsx("p", { children: jsxRuntimeExports.jsx("a", { href: "https://support.8bitdo.com/", target: "_blank", rel: "noopener noreferrer", children: "8BitDo support and release notes \u2197" }) })), jsxRuntimeExports.jsx("small", { children: "Only the manufacturer\u2019s tool installs updates. After updating, reconnect and retest input and wake." })] }));
}
function ConnectionPicker({ path, change, binding, }) {
    return (jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsx("span", { children: "Connection method" }), jsxRuntimeExports.jsx("select", { "aria-label": "Connection method", value: path, onChange: (event) => change(event.target.value), children: Object.keys(connectionNames).map((value) => (jsxRuntimeExports.jsx("option", { value: value, disabled: !matchesPath(value, binding || null), children: connectionNames[value] }, value))) }), jsxRuntimeExports.jsx("small", { children: viaAdapter(path)
                    ? 'Press the adapter’s pairing button, then pair one controller to it. Choose the USB device with controller input. An Xbox name can appear in XInput mode.'
                    : path === 'bluetooth'
                        ? 'Use the PC’s built-in Bluetooth or a standard Bluetooth radio. For an 8BitDo USB Wireless Adapter, choose its own connection method.'
                        : path === 'receiver'
                            ? 'Use the controller’s own receiver. Choose the USB port with controller input.'
                            : path === 'wired'
                                ? 'Connect a USB data cable. Wireless reconnect tests won’t apply.'
                                : 'Choose your adapter above if you know it. A USB ID alone can identify several different receivers.' })] }));
}
function WakeOptions({ profile, onSaved, editor = false, }) {
    const app = useApp();
    const [path, setPath] = reactExports.useState(profile.connection_type || 'auto');
    const [launch, setLaunch] = reactExports.useState(!!profile.wake_launch);
    const [keys, setKeys] = reactExports.useState(profile.shortcuts || noShortcuts);
    const [problem, setProblem] = reactExports.useState('');
    const listener = serviceState(app.status, 'listener');
    const capabilities = statusPart(app.status, 'capabilities');
    const helperAction = listener.active ? 'Restart resume helper' : 'Enable resume helper';
    const binding = profile.binding;
    const active = launch || Object.values(keys).some((value) => value !== 'off');
    const pathChanged = path !== (profile.connection_type || 'auto');
    const dirty = pathChanged || launch !== !!profile.wake_launch ||
        ['steam', 'refresh', 'sleep'].some((key) => keys[key] !== (profile.shortcuts || noShortcuts)[key]);
    const save = () => {
        const revision = app.profiles.revision;
        const current = app.profiles.profiles.find((item) => item.id === profile.id);
        if (!current || current.model_id !== profile.model_id ||
            targetKey(current.binding) !== targetKey(binding) ||
            current.connection_type !== profile.connection_type ||
            current.wake_launch !== profile.wake_launch ||
            JSON.stringify(current.shortcuts) !== JSON.stringify(profile.shortcuts)) {
            setProblem('The profile changed. Reopen the controller and review its connection before saving.');
            return;
        }
        app.confirm({
            title: 'Save controller wake & shortcuts?',
            description: 'USB wake and background services stay unchanged.' +
                (binding?.kind === 'usb' ? ' These choices apply to any pad using this port and USB ID.' : ''),
            summary: [
                profile.nickname + ' · ' + connectionNames[path],
                binding && targetLabel(binding),
                launch
                    ? 'Replace the usual resume routine. On a selected reconnect within 15 seconds, refresh screens for two seconds on Plasma Wayland and request Big Picture.'
                    : profile.wake_launch && !app.profiles.profiles.some((p) => p.id !== profile.id && p.wake_launch)
                        ? 'Turn off automatic launch and restore the usual display and Steam routine.'
                        : 'Automatic launch off for this controller.',
                'Big Picture · ' + pairNames[keys.steam],
                'Screen refresh · ' + pairNames[keys.refresh],
                keys.sleep === 'off' ? 'Sleep · Off' :
                    'Start + Select + B (east) for 4 seconds puts the PC to sleep without another prompt, even during a game. Save your work first.',
            ].filter(Boolean).join('\n'),
            button: 'Save wake options',
            danger: keys.sleep !== 'off',
            onConfirm: async () => {
                const result = await app.run('profile_save', {
                    id: profile.id, revision,
                    changes: {
                        connection_type: path,
                        ...(binding ? { wake_launch: launch, shortcuts: keys } : {}),
                    },
                    ...(active ? { confirm: true } : {}),
                }, 'Save controller wake and shortcuts');
                if (!result) {
                    setProblem('Couldn’t save. Check the connection and refresh the app before trying again.');
                    return;
                }
                setProblem('');
                onSaved(result.profile);
                await app.refreshProfiles();
                app.message('Wake options saved for ' + result.profile.nickname + '.');
            },
        });
    };
    const enable = () => app.confirm({
        title: helperAction + '?',
        description: 'Run the helper now and at login. This activates saved button shortcuts and listens for the next resume.',
        button: helperAction,
        onConfirm: async () => {
            const result = await app.run('listener', { enabled: true }, helperAction);
            if (result)
                await app.refresh();
            setProblem(result ? '' : 'Couldn’t start the helper. Check Settings on the local desktop.');
        },
    });
    return (jsxRuntimeExports.jsxs("section", { className: editor ? 'wake-options' : 'panel wake-options', "aria-label": "Controller wake and shortcuts", children: [!editor && jsxRuntimeExports.jsx("h2", { children: "Pick up and play" }), editor && jsxRuntimeExports.jsx(ConnectionPicker, { path: path, binding: binding, change: (value) => {
                    setPath(value);
                    setLaunch(false);
                    setKeys(noShortcuts);
                } }), jsxRuntimeExports.jsxs("p", { className: "caption", children: [binding ? targetLabel(binding) : 'Preview only. Link your controller in Connect to enable these options.', pathChanged && ' Changing connection method resets launch and shortcuts. Choose them again if needed.'] }), jsxRuntimeExports.jsxs("label", { className: "check-field", children: [jsxRuntimeExports.jsx("input", { type: "checkbox", checked: launch, disabled: !binding, "aria-label": "Automatically launch on controller wake", onChange: (event) => setLaunch(event.target.checked) }), jsxRuntimeExports.jsxs("span", { children: [jsxRuntimeExports.jsx("strong", { children: "Automatically launch on controller wake" }), jsxRuntimeExports.jsxs("small", { children: [noHome(profile.model_id) ? 'Try Start to reconnect. ' : 'Reconnect the controller. ', "After Linux wakes, refresh the TV on Plasma Wayland and request Steam Big Picture."] })] })] }), launch && (jsxRuntimeExports.jsxs(Notice, { title: "This changes the automatic routine for this PC", children: ["The helper replaces the usual resume routine. It waits up to 15 seconds for a selected controller to reconnect, even if a different device woke the PC. Without a match, it skips the routine. All screens may go dark for two seconds and audio may pause.", statusPart(app.status, 'settings').START_STEAM !== '1' &&
                        ' Keep Steam running or turn on “Start Steam if closed” in Settings.'] })), jsxRuntimeExports.jsxs("details", { className: "details", children: [jsxRuntimeExports.jsx("summary", { children: "Button shortcuts while awake" }), jsxRuntimeExports.jsx("p", { children: "Hold a pair for two seconds. Games also receive these buttons. A and B refer to the XInput positions, which may differ from the letters on your pad." }), ['steam', 'refresh'].map((key) => (jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsx("span", { children: key === 'steam' ? 'Steam Big Picture' : 'Refresh all screens' }), jsxRuntimeExports.jsx("select", { disabled: !binding, value: keys[key], onChange: (event) => {
                                    if (!event.target.selectedOptions[0]?.disabled)
                                        setKeys({ ...keys, [key]: event.target.value });
                                }, children: Object.keys(pairNames).map((pair) => (jsxRuntimeExports.jsx("option", { value: pair, disabled: pair !== 'off' && keys[key === 'steam' ? 'refresh' : 'steam'] === pair, children: pairNames[pair] }, pair))) })] }, key))), jsxRuntimeExports.jsxs("label", { className: "check-field", children: [jsxRuntimeExports.jsx("input", { type: "checkbox", disabled: !binding, checked: keys.sleep !== 'off', onChange: (event) => setKeys({ ...keys, sleep: event.target.checked ? 'start-select-b' : 'off' }) }), jsxRuntimeExports.jsxs("span", { children: ["Sleep with Start + Select + B (east)", jsxRuntimeExports.jsx("small", { children: "Holding all three for four seconds puts your PC to sleep without another prompt." })] })] })] }), jsxRuntimeExports.jsxs("div", { className: "button-row", children: [jsxRuntimeExports.jsx("button", { type: "button", className: "button secondary", disabled: !dirty || !app.canChange, onClick: save, children: "Review wake options" }), dirty && jsxRuntimeExports.jsx("span", { className: "subtle", children: "Unsaved changes" })] }), jsxRuntimeExports.jsxs("p", { className: "caption", children: ["Resume helper \u00B7 ", listener.active ? 'Running' : 'Not running', " \u00B7 ", listener.enabled ? 'Starts at login' : 'Off at login', ".", listener.active && ' After updating, restart the helper or reboot once.'] }), binding && !dirty && active && (capabilities.listener === false ? (jsxRuntimeExports.jsx(Notice, { children: "Check the helper in Settings on the active local desktop before testing." })) : (jsxRuntimeExports.jsx("button", { type: "button", className: "button secondary", disabled: !app.canChange, onClick: enable, children: helperAction }))), problem && jsxRuntimeExports.jsx("p", { role: "alert", children: problem })] }));
}
function Wizard() {
    const app = useApp();
    const [step, setStep] = reactExports.useState(app.selected ? 1 : 0), [profile, setProfile] = reactExports.useState(app.selected);
    const [path, setPath] = reactExports.useState(app.selected?.connection_type || 'auto');
    const [modelId, setModelId] = reactExports.useState(app.selected?.model_id || ''), [colorway, setColorway] = reactExports.useState(app.selected?.colorway || ''), [nickname, setNickname] = reactExports.useState(app.selected?.nickname || ''), [color, setColor] = reactExports.useState(app.selected?.color || 'mint'), [player, setPlayer] = reactExports.useState(app.selected?.preferred_player?.toString() || '');
    const [query, setQuery] = reactExports.useState(''), [status, setStatus] = reactExports.useState('All'), [showAll, setShowAll] = reactExports.useState(false), [allUsb, setAllUsb] = reactExports.useState(false);
    const [devices, setDevices] = reactExports.useState(null), [finding, setFinding] = reactExports.useState(false), [radio, setRadio] = reactExports.useState(''), [target, setTarget] = reactExports.useState(app.selected?.binding || null);
    const [persistent, setPersistent] = reactExports.useState(true), [parents, setParents] = reactExports.useState(false), [wakeDone, setWakeDone] = reactExports.useState(false);
    const [plan, setPlan] = reactExports.useState(null), [checking, setChecking] = reactExports.useState(false), [wakeBusy, setWakeBusy] = reactExports.useState(false);
    const [verification, setVerification] = reactExports.useState(null), [answers, setAnswers] = reactExports.useState({ ...EMPTY_ANSWERS });
    const [savedAnswers, setSavedAnswers] = reactExports.useState(false);
    const selectedKey = reactExports.useRef(targetKey(target));
    const devicesRead = reactExports.useRef(0), historyRead = reactExports.useRef(0), planRead = reactExports.useRef(0);
    const chooseTarget = (next) => {
        if (targetKey(next) === selectedKey.current)
            return;
        selectedKey.current = targetKey(next);
        historyRead.current++;
        planRead.current++;
        setTarget(next);
        setWakeDone(false);
        setAnswers({ ...EMPTY_ANSWERS });
        setSavedAnswers(false);
        setVerification(null);
        setPlan(null);
        setChecking(false);
    };
    const chooseRadio = (next) => {
        setRadio(next);
        if (target?.kind === 'bluetooth' && target.adapter !== next)
            chooseTarget(null);
    };
    const choosePath = (next) => {
        setPath(next);
        if (!matchesPath(next, target))
            chooseTarget(null);
    };
    const model = app.catalog?.controllers.find((item) => item.id === modelId) || app.catalog?.unknown;
    const selectedDevice = [...(devices?.usb || []), ...(devices?.bluetooth || [])].find((item) => targetKey(item.target) === targetKey(target));
    const wakeTarget = target?.kind === 'usb' ? target : selectedDevice?.wake_target ?? null;
    const wakeDevice = devices?.usb.find((device) => targetKey(device.target) === targetKey(wakeTarget));
    const canSetWake = wakeDevice?.wake_policy?.manageable === true &&
        (wakeDevice.wakeup === 'enabled' || wakeDevice.wakeup === 'disabled');
    const nativeBluetooth = path === 'bluetooth' || target?.kind === 'bluetooth';
    const dedicated = path === 'auto' || path === 'receiver';
    const standardSetup = dedicated && !nativeBluetooth && !noHome(modelId);
    const usePro3 = modelId === 'pro-3' && dedicated && !nativeBluetooth;
    const pro3Port = usePro3 && target?.kind === 'usb' && ['2dc8:3109', '2dc8:310b'].includes(target.id)
        ? devices?.usb.find((item) => item.target.kind === 'usb' &&
            item.target.port === target.port &&
            ['2dc8:3109', '2dc8:310b'].includes(item.target.id) &&
            item.name?.toLowerCase() === '8bitdo pro 3 receiver')
        : undefined;
    const adapterActive = viaAdapter(path) && selectedDevice?.target.kind === 'usb' &&
        Array.isArray(selectedDevice.gamepads) && selectedDevice.gamepads.length > 0;
    const receiverIdle = (viaAdapter(path) && !adapterActive) ||
        (pro3Port && Array.isArray(pro3Port.gamepads) && pro3Port.gamepads.length === 0);
    const selectedReceiver = pro3Port?.target.kind === 'usb' && targetKey(pro3Port.target) === targetKey(target)
        ? pro3Port.target
        : adapterActive && target?.kind === 'usb' && ['2dc8:3100', '2dc8:3105', '2dc8:3106'].includes(target.id)
            ? target
            : null;
    const savedHub = selectedReceiver && devices?.shared_hubs?.find((hub) => hub.managed && hub.ports.includes(selectedReceiver.port));
    const chooseStep = reactExports.useCallback((value) => {
        setStep(value);
        window.scrollTo({ top: 0, behavior: 'instant' });
    }, []);
    reactExports.useEffect(() => {
        const back = () => {
            if (step > 0)
                chooseStep(step - 1);
            else
                app.navigate('controllers');
        };
        window.addEventListener('button-buddy-back', back);
        return () => window.removeEventListener('button-buddy-back', back);
    }, [step, chooseStep, app.navigate]);
    reactExports.useEffect(() => {
        document.querySelector('[data-page-heading]')?.focus({ preventScroll: true });
    }, [step]);
    const findDevices = reactExports.useCallback(async () => {
        const generation = ++devicesRead.current;
        setFinding(true);
        try {
            const result = await app.client.read('devices', { all: allUsb });
            if (devicesRead.current === generation)
                setDevices(result);
        }
        catch (error) {
            if (devicesRead.current === generation) {
                setDevices(null);
                app.report(error);
            }
        }
        finally {
            if (devicesRead.current === generation)
                setFinding(false);
        }
    }, [app.client, app.report, allUsb]);
    reactExports.useEffect(() => {
        if (step >= 1 && step <= 2)
            void findDevices();
    }, [step, findDevices]);
    const checkSetup = reactExports.useCallback(async () => {
        if (!target)
            return;
        const key = targetKey(target), generation = ++planRead.current;
        setChecking(true);
        setPlan(null);
        try {
            const result = await app.client.read('setup_check', { target });
            if (selectedKey.current === key && planRead.current === generation)
                setPlan(result);
        }
        catch (error) {
            if (selectedKey.current === key && planRead.current === generation)
                app.report(error);
        }
        finally {
            if (selectedKey.current === key && planRead.current === generation)
                setChecking(false);
        }
    }, [target, app.client, app.report]);
    reactExports.useEffect(() => {
        if (step === 3 && standardSetup)
            void checkSetup();
    }, [step, checkSetup, standardSetup]);
    const readHistory = reactExports.useCallback(async () => {
        if (!target)
            return;
        const key = targetKey(target), generation = ++historyRead.current;
        try {
            const result = await app.client.read('verification_history', { target });
            if (selectedKey.current === key && historyRead.current === generation)
                setVerification(result);
        }
        catch (error) {
            if (selectedKey.current === key && historyRead.current === generation)
                app.report(error);
        }
    }, [target, app.client, app.report]);
    reactExports.useEffect(() => {
        if (step >= 4)
            void readHistory();
    }, [step, readHistory]);
    const invalidateTrial = () => {
        if (selectedKey.current !== targetKey(target))
            return;
        historyRead.current++;
        setSavedAnswers(false);
        setAnswers({ ...EMPTY_ANSWERS });
        setVerification(null);
    };
    async function saveProfile() {
        const result = await app.run('profile_save', {
            ...(profile ? { id: profile.id } : {}),
            revision: app.profiles.revision,
            changes: {
                model_id: modelId,
                colorway: colorway || null,
                nickname: nickname.trim(),
                color,
                preferred_player: player ? Number(player) : null,
                ...(profile ? {} : { binding: null }),
            },
        }, 'Save controller label');
        if (result) {
            setProfile(result.profile);
            setPath(result.profile.connection_type || 'auto');
            await app.refreshProfiles();
            chooseStep(1);
        }
    }
    async function useConnection() {
        if (!target || !profile || !canLink)
            return;
        const key = targetKey(target);
        const result = await app.run('profile_save', { id: profile.id, revision: app.profiles.revision, changes: { binding: target, connection_type: path } }, 'Link controller connection');
        if (result) {
            setProfile(result.profile);
            await app.refreshProfiles();
            if (selectedKey.current === key) {
                app.setTarget(target);
                chooseStep(2);
            }
        }
    }
    function reviewControllerWake() {
        if (target?.kind !== 'bluetooth' || !selectedDevice?.paired ||
            typeof selectedDevice.wake_allowed !== 'boolean')
            return;
        const enabled = !selectedDevice.wake_allowed;
        const label = enabled ? 'Allow controller wake' : 'Turn off controller wake';
        app.confirm({
            title: label + '?',
            description: enabled
                ? 'Allow this paired controller to request wake from sleep. The radio’s USB wake setting stays unchanged.'
                : 'Remove wake permission for this controller. Pairing and the radio’s USB wake setting stay unchanged.',
            summary: deviceName(selectedDevice) + ' · ' + targetLabel(target),
            button: label,
            onConfirm: async () => {
                invalidateTrial();
                await app.run('bluetooth_wake', { target, enabled, confirm: true }, label);
                await findDevices();
            },
        });
    }
    async function reviewWake(state = 'enabled', undo = false, savedTarget, receiverOnly = false) {
        const baseTarget = savedTarget || wakeTarget;
        if (!baseTarget)
            return;
        const managedIdentity = savedTarget ? '' : text(wakeDevice?.wake_policy?.managed_identity);
        const policyTarget = undo && baseTarget.kind === 'usb' && /^[a-f0-9]{4}:[a-f0-9]{4}$/.test(managedIdentity)
            ? { ...baseTarget, id: managedIdentity }
            : baseTarget;
        const choices = {
            target: policyTarget,
            state,
            persistent: undo || receiverOnly ? false : persistent,
            parents: undo || receiverOnly || state === 'disabled' ? false : parents,
            ...(receiverOnly ? { receiver_only: true } : {}),
            ...(undo ? { undo: true } : {}),
        };
        setWakeBusy(true);
        const key = selectedKey.current;
        try {
            const review = await app.client.read('wake_preview', choices);
            if (selectedKey.current !== key)
                return;
            app.confirm({
                title: undo
                    ? 'Restore the previous USB wake policy?'
                    : state === 'enabled'
                        ? 'Allow this connection to wake the PC?'
                        : 'Disable wake for this connection?',
                description: receiverOnly
                    ? 'Enable wake for this USB port and ID until reset or reboot. Hubs and login settings stay unchanged. Choose Review receiver restore after testing.'
                    : 'Review the exact USB connection below. Your desktop may ask for administrator approval. This checks wake settings; the physical wake test comes later.',
                summary: review.summary,
                button: undo ? 'Restore wake policy' : 'Apply wake settings',
                onConfirm: async () => {
                    if (selectedKey.current === key)
                        invalidateTrial();
                    const result = await app.run('wake_apply', { ...choices, review: review.review, confirm: true }, undo ? 'Restore USB wake policy' : 'Apply USB wake settings');
                    if (result) {
                        if (selectedKey.current === key && targetKey(baseTarget) === targetKey(wakeTarget))
                            setWakeDone(!undo && state === 'enabled' && result.verified === true);
                        await findDevices();
                        app.message(result.verified === true
                            ? undo
                                ? 'The saved wake policy was removed. Reconnect the controller before testing or applying a new wake choice.'
                                : receiverOnly
                                    ? 'Receiver wake is enabled for this test. Check the PC separately, then review receiver restore.'
                                    : 'The wake settings were applied and read back. Test waking this PC in the final step.'
                            : 'The action returned, but wake settings need another check before relying on them.');
                    }
                },
            });
        }
        catch (error) {
            app.report(error);
        }
        finally {
            setWakeBusy(false);
        }
    }
    async function reviewSharedHub(hub, undo) {
        if (!undo && !selectedReceiver)
            return;
        const choices = undo
            ? { shared_hub: hub.key, undo: true }
            : { shared_hub: hub.key, target: selectedReceiver };
        const key = selectedKey.current;
        setWakeBusy(true);
        try {
            const review = await app.client.read('wake_preview', choices);
            if (selectedKey.current !== key)
                return;
            app.confirm({
                title: undo ? 'Restore the original hub setting?' : 'Enable shared hub wake?',
                description: undo
                    ? 'Remove the saved rule and restore the original wake setting for every port on this hub.'
                    : hubWarning,
                summary: review.summary,
                button: undo ? 'Restore hub setting' : 'Enable shared hub wake',
                danger: true,
                onConfirm: async () => {
                    invalidateTrial();
                    await app.run('wake_apply', { ...choices, review: review.review, confirm: true }, undo ? 'Restore hub setting' : 'Enable shared hub wake');
                    await findDevices();
                },
            });
        }
        catch (error) {
            app.report(error);
        }
        finally {
            setWakeBusy(false);
        }
    }
    async function saveObservations() {
        if (!target)
            return;
        const key = targetKey(target);
        const result = await app.run('verification_record', { target, answers }, 'Save my test observations');
        if (result) {
            if (selectedKey.current !== key)
                return;
            setSavedAnswers(true);
            await readHistory();
            app.message('Your observations are saved for this connection, with today’s setup context.');
        }
    }
    if (!app.catalog)
        return (jsxRuntimeExports.jsx(Empty, { title: "The controller list could not be loaded.", children: "Use Refresh current state above, or reopen PudgyPad from your launcher." }));
    const tokens = (value) => value.toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
    const words = tokens(query);
    const matches = app.catalog.controllers.flatMap((item) => {
        if (status !== 'All' && item.verified !== (status === 'Verified'))
            return [];
        const names = tokens([item.name, item.id, item.family, ...item.aliases].join(' '));
        const extra = words.filter((word) => !names.some((name) => name.startsWith(word)));
        const finishes = extra.length
            ? item.colorways.filter((finish) => extra.every((word) => tokens(finish.name).some((token) => token.startsWith(word))))
            : [];
        if (extra.length && !finishes.length)
            return [];
        return [{ item, match: finishes.length === 1 ? finishes[0] : undefined }];
    });
    const visible = words.length || showAll ? matches : matches.slice(0, 6);
    const defaultName = (item) => item && item.id !== 'unknown' ? item.name.replace(/^8BitDo /, '').slice(0, 80) : 'My controller';
    const chooseModel = (item) => {
        if (item.id !== modelId)
            setColorway('');
        if (!nickname || (!profile && nickname === defaultName(model)))
            setNickname(defaultName(item));
        setModelId(item.id);
    };
    const pairing = path === 'bluetooth';
    const devicesList = pairing
        ? (devices?.bluetooth || []).filter((device) => device.target.kind === 'bluetooth' && device.target.adapter === radio)
        : [...(devices?.usb || []).filter((item) => item.kind !== 'bluetooth' || allUsb),
            ...(devices?.bluetooth || [])];
    const canLink = !!selectedDevice && devicesList.includes(selectedDevice) &&
        !finding && !receiverIdle && matchesPath(path, target) &&
        !(target?.kind === 'usb' && selectedDevice.kind === 'bluetooth');
    const hubPanels = (usePro3 || viaAdapter(path)) &&
        devices?.shared_hubs?.map((hub) => {
            const selected = selectedReceiver && hub.ports.includes(selectedReceiver.port);
            if (!selected && !hub.managed)
                return null;
            return (jsxRuntimeExports.jsxs("section", { className: "panel", "aria-label": `Shared hub wake · ${hub.hub}`, children: [jsxRuntimeExports.jsxs("h2", { children: ["Shared hub wake \u00B7 ", hub.hub] }), jsxRuntimeExports.jsxs("p", { "aria-live": "polite", children: [hub.managed ? 'Saved for reboots' : 'Optional', " \u00B7 Hub wake is currently ", hub.state, ".", selected
                                ? ` USB ${selectedReceiver.port} is on this hub.`
                                : ' No receiver selected on this hub.'] }), jsxRuntimeExports.jsx(Notice, { tone: "warning", children: hubWarning }), jsxRuntimeExports.jsxs("p", { children: ["Turning off this option restores the original hub setting (", hub.original, ")."] }), jsxRuntimeExports.jsxs("div", { className: "button-row", children: [selected && (!hub.managed || hub.state === 'disabled') && (jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !app.canChange || finding || wakeBusy, onClick: () => void reviewSharedHub(hub, false), children: "Review shared hub wake" })), hub.managed && (jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !app.canChange || finding || wakeBusy, onClick: () => void reviewSharedHub(hub, true), children: "Review hub restore" }))] })] }, hub.key));
        });
    return (jsxRuntimeExports.jsxs("div", { className: "wizard", children: [jsxRuntimeExports.jsxs("div", { className: "wizard-top", children: [jsxRuntimeExports.jsxs("button", { className: "text-button", onClick: () => (step ? chooseStep(step - 1) : app.navigate('controllers')), children: [jsxRuntimeExports.jsx(Icon, { name: "back" }), step ? 'Back' : 'My controllers'] }), jsxRuntimeExports.jsx("span", { children: profile?.nickname || 'New controller setup' })] }), jsxRuntimeExports.jsx("ol", { className: "stepper", "aria-label": "Setup progress", children: steps.map((label, index) => (jsxRuntimeExports.jsxs("li", { className: step === index || (step === 5 && index === 4)
                        ? 'current'
                        : step > index
                            ? 'complete'
                            : '', "aria-current": step === index ? 'step' : undefined, children: [jsxRuntimeExports.jsx("span", { className: "step-number", children: step > index ? jsxRuntimeExports.jsx(Icon, { name: "check" }) : index + 1 }), jsxRuntimeExports.jsx("span", { children: index === 2 && nativeBluetooth ? 'Bluetooth wake' : label })] }, label))) }), step === 0 && (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx(Heading, { eyebrow: "FIRST, A FAMILIAR FACE", title: "Which controller is yours?", children: "Choose your model, then its colorway. We\u2019ll find the connection in the next step." }), jsxRuntimeExports.jsxs("div", { className: "picker-layout", children: [jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsxs("label", { className: "search-field", children: [jsxRuntimeExports.jsx(Icon, { name: "search" }), jsxRuntimeExports.jsx("input", { type: "search", value: query, onChange: (event) => setQuery(event.target.value), placeholder: "Search by model, NSO, color or edition", "aria-label": "Search controller models" })] }), jsxRuntimeExports.jsx("div", { className: "model-filters", role: "group", "aria-label": "Verification status", children: ['All', 'Verified', 'Unverified'].map((value) => (jsxRuntimeExports.jsx("button", { "aria-pressed": status === value, onClick: () => {
                                                setStatus(value);
                                                setShowAll(false);
                                            }, children: value }, value))) }), jsxRuntimeExports.jsxs("p", { className: "caption", role: "status", children: [matches.length, " ", matches.length === 1 ? 'model' : 'models', " \u00B7 Verified models have a tested setup. Check the connection shown for your model."] }), jsxRuntimeExports.jsx("div", { className: "model-grid", children: visible.map(({ item, match }) => (jsxRuntimeExports.jsxs("button", { className: `model-card ${modelId === item.id ? 'chosen' : ''}`, "aria-pressed": modelId === item.id, onClick: () => chooseModel(item), children: [jsxRuntimeExports.jsx(ModelImage, { model: item, colorway: match?.id || (modelId === item.id ? colorway : null) }), jsxRuntimeExports.jsxs("span", { className: "model-name", children: [item.name.replace(/^8BitDo /, ''), match && jsxRuntimeExports.jsx("span", { className: "matched-finish", children: match.name })] }), jsxRuntimeExports.jsx(VerifiedBadge, { model: item }), modelId === item.id && (jsxRuntimeExports.jsx("span", { className: "selected-check", children: jsxRuntimeExports.jsx(Icon, { name: "check" }) }))] }, item.id))) }), !matches.length && (jsxRuntimeExports.jsxs("div", { className: "subtle", children: ["No matching model.", ' ', jsxRuntimeExports.jsx("button", { className: "text-button", onClick: () => {
                                                    setQuery('');
                                                    setStatus('All');
                                                }, children: "Clear filters" })] })), !words.length && matches.length > 6 && (jsxRuntimeExports.jsxs("button", { className: "text-button show-more", onClick: () => setShowAll(!showAll), children: [showAll ? 'Show common models' : `See all ${matches.length} controllers`, ' ', jsxRuntimeExports.jsx(Icon, { name: "chevron" })] })), status !== 'Verified' && jsxRuntimeExports.jsxs("button", { className: `unknown-controller ${modelId === 'unknown' ? 'chosen' : ''}`, onClick: () => app.catalog && chooseModel(app.catalog.unknown), "aria-pressed": modelId === 'unknown', children: [jsxRuntimeExports.jsx(Icon, { name: "controller" }), jsxRuntimeExports.jsx("span", { children: "Another controller / I\u2019m not sure" }), jsxRuntimeExports.jsx(Icon, { name: "chevron" })] }), jsxRuntimeExports.jsx("p", { className: "caption", children: "Photos show example finishes. All colorways of the same model share its setup." })] }), jsxRuntimeExports.jsxs("aside", { className: "panel personalize", children: [jsxRuntimeExports.jsx("p", { className: "eyebrow", children: "MAKE IT YOURS" }), jsxRuntimeExports.jsx("h2", { children: modelId ? defaultName(model) : 'Choose a model' }), jsxRuntimeExports.jsx(ModelImage, { model: modelId ? model : undefined, colorway: colorway }), modelId && model?.verified && (jsxRuntimeExports.jsxs("div", { className: "model-evidence", children: [jsxRuntimeExports.jsx(VerifiedBadge, { model: model }), jsxRuntimeExports.jsx("p", { children: model.evidence })] })), modelId && jsxRuntimeExports.jsx("p", { className: "model-note", children: model?.connection_note }), jsxRuntimeExports.jsxs("form", { onSubmit: (event) => {
                                            event.preventDefault();
                                            void saveProfile();
                                        }, children: [jsxRuntimeExports.jsx(ColorwayPicker, { model: model, value: colorway, onChange: setColorway }), jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsx("span", { children: "Controller name" }), jsxRuntimeExports.jsx("input", { value: nickname, onChange: (event) => setNickname(event.target.value), placeholder: "e.g. Living room controller", maxLength: 80, required: true })] }), jsxRuntimeExports.jsx(ColorPicker, { colors: app.catalog.colors, value: color, onChange: setColor }), jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsxs("span", { children: ["Preferred player ", jsxRuntimeExports.jsx("small", { children: "optional" })] }), jsxRuntimeExports.jsxs("select", { value: player, onChange: (event) => setPlayer(event.target.value), children: [jsxRuntimeExports.jsx("option", { value: "", children: "No preference" }), [1, 2, 3, 4].map((number) => (jsxRuntimeExports.jsxs("option", { value: number, children: ["Player ", number] }, number)))] }), jsxRuntimeExports.jsx("small", { children: "This label does not change Steam\u2019s player order or controller lights." })] }), jsxRuntimeExports.jsxs("button", { className: "button primary full", disabled: !app.canChange || !modelId || !nickname.trim(), type: "submit", children: ["Save & connect ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] })] })] })] })] })), step === 1 && (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsxs(Heading, { eyebrow: "LET\u2019S FIND EACH OTHER", title: "Connect your controller.", actions: !pairing && (jsxRuntimeExports.jsxs("button", { className: "button secondary", disabled: finding, onClick: () => {
                                void findDevices();
                            }, children: [jsxRuntimeExports.jsx(Icon, { name: "refresh" }), finding ? 'Looking…' : 'Look again'] })), children: [jsxRuntimeExports.jsx(Notice, { title: "Set up and test on the TV or monitor you\u2019ll play on", children: "Over Remote Desktop (RDP) or SSH, PudgyPad may see the receiver but lack permission to read your button presses." }), pairing ? (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: ["Choose the radio you want to use with ", profile?.nickname || 'your controller', "."] })) : usePro3 ? (jsxRuntimeExports.jsx(jsxRuntimeExports.Fragment, { children: "For 2.4 GHz, plug in the Pro 3 receiver, undock the controller and set its rear switch to S/X. Press Start and wait for a solid light. Choose Look again, then select the receiver with controller input. Home (\u2665) is your Guide button." })) : (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: ["Plug in its receiver or USB cable, or connect it over Bluetooth. Choose the connection that belongs to ", profile?.nickname || 'your controller', "."] }))] }), jsxRuntimeExports.jsxs("div", { className: "panel connection-method", children: [jsxRuntimeExports.jsx(ConnectionPicker, { path: path, change: choosePath }), !pairing && (jsxRuntimeExports.jsxs("button", { className: "text-button", onClick: () => choosePath('bluetooth'), children: ["Pair a Bluetooth controller ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] })), modelId === 'nso-gamecube' && viaAdapter(path) && (jsxRuntimeExports.jsx(Notice, { tone: "warning", children: "Pairing the NSO GameCube controller with this adapter is unconfirmed." })), noHome(modelId) && (jsxRuntimeExports.jsx("p", { children: "Try Start to reconnect. These controllers have no Home button. You can choose shortcuts in TV & Steam." })), model?.verified && (jsxRuntimeExports.jsx("p", { children: path === 'receiver' ? model.evidence :
                                    'Only the 2.4 GHz receiver setup has been verified for this model. Check other connections separately.' })), !matchesPath(path, target) && (jsxRuntimeExports.jsx(Notice, { children: path === 'bluetooth' ? 'Choose the Bluetooth controller by address.' :
                                    'Choose the matching USB connection below.' })), target?.kind === 'usb' && selectedDevice?.kind === 'bluetooth' ? (jsxRuntimeExports.jsx(Notice, { children: "That\u2019s the radio. Choose PC Bluetooth to link a controller paired to it." })) : viaAdapter(path) && selectedDevice && !adapterActive && (jsxRuntimeExports.jsx(Notice, { children: "Turn on the paired controller. Choose Look again and select the active USB device before linking." })), profile?.binding && (targetKey(profile.binding) !== targetKey(target) || path !== (profile.connection_type || 'auto')) && (jsxRuntimeExports.jsx("p", { children: "Linking a different connection clears this controller\u2019s automatic launch and shortcut choices." }))] }), pairing && (jsxRuntimeExports.jsx(BluetoothPanel, { modelId: modelId, initialAdapter: target?.kind === 'bluetooth' ? target.adapter : radio, onAdapterChange: chooseRadio, onRefresh: findDevices, onConnected: async (connected) => {
                            chooseTarget(connected);
                            await findDevices();
                        } })), jsxRuntimeExports.jsxs("div", { className: pairing ? undefined : 'split-layout', children: [jsxRuntimeExports.jsxs("section", { className: "device-section", children: [pairing && jsxRuntimeExports.jsx("h2", { children: "Connected controllers" }), devices &&
                                        !pairing &&
                                        profile?.binding?.kind === 'usb' &&
                                        !devices.usb.some((device) => targetKey(device.target) === targetKey(profile.binding)) && (jsxRuntimeExports.jsxs(Notice, { title: "The saved receiver is not connected.", children: [jsxRuntimeExports.jsx("p", { children: "You can review removing its saved USB wake policy while it is unplugged. Reconnect the receiver before enabling wake or starting a physical test." }), jsxRuntimeExports.jsx("button", { className: "button secondary small", disabled: !app.canChange || wakeBusy, onClick: () => {
                                                    if (profile.binding)
                                                        void reviewWake('enabled', true, profile.binding);
                                                }, children: "Review saved wake policy restore" })] })), pairing && target && !selectedDevice && !finding && (jsxRuntimeExports.jsx(Notice, { tone: "warning", children: "Linux hasn\u2019t identified the selected device as a connected gamepad on this radio. Check its input mode, then choose Refresh Bluetooth." })), finding && !devices ? (jsxRuntimeExports.jsx(Loader, { label: "Looking for your controller\u2026" })) : devicesList.length ? (jsxRuntimeExports.jsx("div", { className: "device-list", children: devicesList.map((device, index) => (jsxRuntimeExports.jsx(DeviceCard, { device: device, selected: targetKey(target) === targetKey(device.target), choose: () => chooseTarget(device.target) }, targetKey(device.target) || index))) })) : pairing ? (!target && jsxRuntimeExports.jsx("p", { className: "subtle", children: "No gamepad connected on this radio yet." })) : (jsxRuntimeExports.jsx(Empty, { title: "Nothing connected yet.", children: "Turn on the controller, check its mode switch, and use a data-capable USB cable or its receiver. Then choose Look again." })), devices?.problems.map((problem) => (jsxRuntimeExports.jsx(Notice, { tone: "warning", children: problem }, problem))), !pairing && (jsxRuntimeExports.jsxs("label", { className: "check-field", children: [jsxRuntimeExports.jsx("input", { type: "checkbox", checked: allUsb, onChange: (event) => setAllUsb(event.target.checked) }), jsxRuntimeExports.jsx("span", { children: "Show all USB devices" })] }))] }), !pairing && (jsxRuntimeExports.jsxs("aside", { className: "panel guidance", children: [jsxRuntimeExports.jsx(Icon, { name: "controller" }), jsxRuntimeExports.jsx("h2", { children: "One connection at a time." }), jsxRuntimeExports.jsx("p", { children: "The controller picture is a label. This step links the exact receiver, cable, or Bluetooth connection detected on your PC." }), jsxRuntimeExports.jsx("p", { children: "Two identical receivers can appear separately. Unplug the one you want, choose Look again, then reconnect it if you need help telling them apart." })] }))] }), pro3Port && (jsxRuntimeExports.jsx(ReceiverWake, { device: pro3Port, selected: targetKey(target) === targetKey(pro3Port.target), busy: finding || wakeBusy, scan: () => void findDevices(), review: (undo) => void reviewWake('enabled', undo, undefined, !undo) })), hubPanels, usePro3 && target && (jsxRuntimeExports.jsx(Pro3Controls, { target: target, connected: !!selectedReceiver && Array.isArray(pro3Port?.gamepads) && pro3Port.gamepads.length === 1, onChange: invalidateTrial }, targetKey(target))), jsxRuntimeExports.jsxs("div", { className: "wizard-actions", children: [jsxRuntimeExports.jsx("span", { children: target ? targetLabel(target) : 'Choose a detected connection to continue.' }), jsxRuntimeExports.jsxs("button", { className: "button primary", disabled: !app.canChange || !canLink, onClick: () => {
                                    void useConnection();
                                }, children: ["Use this connection ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] })] })] })), step === 2 && (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx(Heading, { eyebrow: "A LITTLE WAKE-UP CALL", title: "Wake up, ready to play.", actions: nativeBluetooth && (jsxRuntimeExports.jsxs("button", { className: "button secondary", disabled: finding || wakeBusy || !app.canChange, onClick: () => void findDevices(), children: [jsxRuntimeExports.jsx(Icon, { name: "refresh" }), " Check again"] })), children: nativeBluetooth
                            ? 'Check the controller and its radio separately. Keep a keyboard handy for the sleep test.'
                            : 'Let this USB connection request wake from sleep. Your PC, receiver, and controller still need to support it.' }), pro3Port && selectedReceiver && missingWakeSwitch(pro3Port) ? (jsxRuntimeExports.jsx(Pro3WakeHint, { device: pro3Port })) : usePro3 && target?.kind === 'usb' ? (jsxRuntimeExports.jsx(Notice, { children: "Docking can change the Pro 3 USB ID. A saved receiver setting covers only the selected ID and port. Test wake with another way to turn the PC on nearby." })) : viaAdapter(path) ? (jsxRuntimeExports.jsx(Notice, { children: "Keep the controller on during setup. When you turn it off for the wake test, leave the adapter plugged in. Keep the active USB ID linked even if the ID changes. If wake fails, try a direct USB port." })) : null, hubPanels, jsxRuntimeExports.jsxs("div", { className: nativeBluetooth ? 'split-layout bluetooth-wake' : 'split-layout', children: [target?.kind === 'bluetooth' && (jsxRuntimeExports.jsxs("section", { className: "panel wake-panel", "aria-label": "Controller wake", children: [jsxRuntimeExports.jsx("div", { className: "feature-symbol", children: jsxRuntimeExports.jsx(Icon, { name: "bluetooth" }) }), jsxRuntimeExports.jsx("h2", { children: "Controller wake" }), jsxRuntimeExports.jsx("p", { children: selectedDevice ? deviceName(selectedDevice) : profile?.nickname }), jsxRuntimeExports.jsx("div", { className: "connection-pill", children: targetLabel(target) }), !selectedDevice ? (jsxRuntimeExports.jsx(Notice, { children: "Reconnect the controller on this radio and choose Check again." })) : !selectedDevice.paired ? (jsxRuntimeExports.jsx(Notice, { children: "Go back to Connect and pair this controller before allowing wake." })) : typeof selectedDevice.wake_allowed !== 'boolean' ? (jsxRuntimeExports.jsx(Notice, { children: "Linux didn\u2019t report a wake permission for this controller. You can still check the radio and test the controller." })) : (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("dl", { className: "fact-list", "aria-live": "polite", children: jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("dt", { children: "Wake permission" }), jsxRuntimeExports.jsx("dd", { children: selectedDevice.wake_allowed ? 'Allowed' : 'Off' })] }) }), jsxRuntimeExports.jsx("p", { children: "This permission applies only to the paired controller above." }), jsxRuntimeExports.jsx("button", { className: selectedDevice.wake_allowed ? 'button secondary' : 'button primary', disabled: !app.canChange || wakeBusy || finding, onClick: reviewControllerWake, children: selectedDevice.wake_allowed ? 'Turn off controller wake' : 'Allow controller wake' })] }))] })), jsxRuntimeExports.jsxs("section", { className: "panel wake-panel", children: [jsxRuntimeExports.jsx("div", { className: "feature-symbol", children: jsxRuntimeExports.jsx(Icon, { name: "power" }) }), jsxRuntimeExports.jsx("h2", { children: nativeBluetooth
                                            ? 'Bluetooth radio wake'
                                            : canSetWake
                                                ? 'Set up USB wake'
                                                : pro3Port
                                                    ? 'Receiver wake unavailable'
                                                    : 'USB wake unavailable' }), jsxRuntimeExports.jsx("p", { children: nativeBluetooth && !wakeTarget
                                            ? 'No matching USB radio was found. You can continue setup without changing USB wake.'
                                            : canSetWake
                                                ? 'Review the detected connection before changing its wake settings.'
                                                : wakeDevice
                                                    ? text(wakeDevice.wake_policy?.reason) || 'Linux has no usable wake switch for this device.'
                                                    : 'No matching USB device was found. Go back and choose Look again to check the port and ID.' }), nativeBluetooth && wakeTarget && (jsxRuntimeExports.jsx(Notice, { tone: "warning", children: "Built-in Bluetooth often uses USB internally. Allowing wake on this radio can let other paired devices wake your PC." })), wakeTarget && (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsxs("div", { className: "connection-pill", children: [jsxRuntimeExports.jsx(Icon, { name: "usb" }), targetLabel(wakeTarget)] }), jsxRuntimeExports.jsxs("dl", { className: "fact-list", children: [jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("dt", { children: pro3Port ? 'Receiver wake setting' : 'Current wake setting' }), jsxRuntimeExports.jsx("dd", { children: text(wakeDevice?.wakeup, text(object(wakeDevice?.wake_policy)
                                                                    ? wakeDevice.wake_policy.state
                                                                    : undefined, 'Check required')) })] }), jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("dt", { children: pro3Port ? 'Saved receiver policy' : 'Saved policy' }), jsxRuntimeExports.jsx("dd", { children: wakeDevice?.wake_policy?.persistent
                                                                    ? 'Saved for this USB connection'
                                                                    : 'Not saved' })] })] }), !canSetWake && (jsxRuntimeExports.jsx(Notice, { children: savedHub
                                                    ? 'Your shared hub setting is separate. Continue to TV & Steam and test wake in the final step.'
                                                    : 'Choose Skip USB wake to keep setting up TV and Steam. Have another way to wake the PC.' })), canSetWake && (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsxs("label", { className: "check-field", children: [jsxRuntimeExports.jsx("input", { type: "checkbox", checked: persistent, onChange: (event) => {
                                                                    setPersistent(event.target.checked);
                                                                    setWakeDone(false);
                                                                } }), jsxRuntimeExports.jsxs("span", { children: ["Keep this wake setting after reconnects and restarts", jsxRuntimeExports.jsx("small", { children: "The saved policy is scoped to this USB path and device." })] })] }), jsxRuntimeExports.jsxs("label", { className: "check-field", children: [jsxRuntimeExports.jsx("input", { type: "checkbox", checked: parents, onChange: (event) => {
                                                                    setParents(event.target.checked);
                                                                    setWakeDone(false);
                                                                } }), jsxRuntimeExports.jsxs("span", { children: ["Include supported external USB hubs", jsxRuntimeExports.jsx("small", { children: "Use this when the controller connects through a hub. The review lists every affected device." })] })] }), jsxRuntimeExports.jsxs("button", { className: "button primary", disabled: !app.canChange || wakeBusy || finding, onClick: () => {
                                                            void reviewWake();
                                                        }, children: [wakeBusy ? 'Preparing review…' : 'Review wake settings', " ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] }), wakeDone && wakeDevice?.wakeup === 'enabled' && (jsxRuntimeExports.jsx(Notice, { tone: "success", children: "Wake settings were verified. We\u2019ll test physical wake in the final step." }))] })), (canSetWake || wakeDevice?.wake_policy?.managed === true) && (jsxRuntimeExports.jsxs("details", { className: "details", children: [jsxRuntimeExports.jsx("summary", { children: canSetWake ? 'Disable or restore USB wake' : 'Restore USB wake' }), jsxRuntimeExports.jsx("p", { children: "Review these changes before applying them. Restore removes PudgyPad\u2019s saved policy for this connection." }), jsxRuntimeExports.jsxs("div", { className: "button-row", children: [canSetWake && (jsxRuntimeExports.jsx("button", { className: "button secondary small", disabled: !app.canChange || wakeBusy, onClick: () => {
                                                                    void reviewWake('disabled');
                                                                }, children: "Review disable wake" })), jsxRuntimeExports.jsx("button", { className: "button secondary small", disabled: !app.canChange || wakeBusy, onClick: () => {
                                                                    void reviewWake('enabled', true);
                                                                }, children: "Review restore policy" })] })] }))] }))] }), !nativeBluetooth && (jsxRuntimeExports.jsxs("aside", { className: "panel guidance", children: [jsxRuntimeExports.jsx(Icon, { name: "help" }), jsxRuntimeExports.jsx("h2", { children: "Sleep and power-off are different." }), jsxRuntimeExports.jsx("p", { children: "USB wake here is for sleep. Starting from a full shutdown depends on your motherboard firmware and standby power." }), jsxRuntimeExports.jsx("p", { children: "A successful settings check does not prove physical wake. Keep a keyboard or the PC\u2019s power button handy when you test." }), jsxRuntimeExports.jsxs("button", { className: "text-button", onClick: () => app.navigate('help'), children: ["Read power-on guidance ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] })] }))] }), jsxRuntimeExports.jsxs("div", { className: "wizard-actions", children: [!savedHub && (jsxRuntimeExports.jsx("button", { className: "text-button", onClick: () => chooseStep(3), children: "Skip USB wake" })), jsxRuntimeExports.jsxs("button", { className: "button primary", onClick: () => chooseStep(3), children: ["Continue to TV & Steam ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] })] })] })), step === 3 && (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx(Heading, { eyebrow: "YOUR LIVING ROOM ROUTINE", title: "Bring your TV & Steam together.", actions: standardSetup && (jsxRuntimeExports.jsxs("button", { className: "button secondary", disabled: checking, onClick: () => {
                                void checkSetup();
                            }, children: [jsxRuntimeExports.jsx(Icon, { name: "refresh" }), "Check again"] })), children: "Choose what happens after the PC wakes. Test physical wake separately on your TV." }), jsxRuntimeExports.jsx(ConsoleSetup, { wizard: true }), viaAdapter(path) && (jsxRuntimeExports.jsxs("p", { className: "subtle", children: ["Adapter wake \u00B7 ", wakeDevice?.wakeup || 'unknown', " \u00B7 Shared hub wake \u00B7 ", savedHub?.state || 'no saved rule'] })), profile && (jsxRuntimeExports.jsx(WakeOptions, { profile: profile, onSaved: (updated) => {
                            setProfile(updated);
                            invalidateTrial();
                        } })), standardSetup && (checking ? (jsxRuntimeExports.jsx(Loader, { label: "Checking this connection and your desktop\u2026" })) : plan ? (jsxRuntimeExports.jsxs("section", { className: "panel setup-plan", children: [jsxRuntimeExports.jsxs("div", { className: "section-heading", children: [jsxRuntimeExports.jsx("h2", { children: plan.ready ? 'Your setup is ready for a test.' : 'Here’s the plan.' }), jsxRuntimeExports.jsx("span", { className: `badge ${plan.ready ? 'good' : ''}`, children: plan.ready ? 'Settings checked' : 'Review required' })] }), plan.checks?.length ? (jsxRuntimeExports.jsx("ul", { className: "check-list", children: plan.checks.map((check) => (jsxRuntimeExports.jsxs("li", { children: [jsxRuntimeExports.jsx(Icon, { name: "check" }), check] }, check))) })) : null, plan.blockers?.map((blocker) => (jsxRuntimeExports.jsx(Notice, { tone: "warning", children: blocker }, blocker))), plan.actions?.length ? (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("h3", { children: "Changes to make" }), jsxRuntimeExports.jsx("ul", { className: "action-list", children: plan.actions.map((action) => (jsxRuntimeExports.jsx("li", { children: action }, action))) })] })) : null, jsxRuntimeExports.jsx(Details, { title: "Review the complete plan", value: plan.summary }), jsxRuntimeExports.jsxs("div", { className: "button-row", children: [jsxRuntimeExports.jsx("button", { className: "button primary", disabled: !app.canChange || !!plan.blockers?.length || plan.ready, onClick: () => app.confirm({
                                            title: 'Apply this TV & Steam setup?',
                                            description: 'The app will recheck this exact connection and the reviewed plan. If packages or driver changes are needed, your desktop may ask for administrator approval.',
                                            summary: plan.summary,
                                            button: 'Apply reviewed setup',
                                            onConfirm: async () => {
                                                invalidateTrial();
                                                const result = await app.run('setup_apply', { target, review: plan.review, confirm: true }, 'Apply TV & Steam setup');
                                                if (result) {
                                                    setPlan(result);
                                                    await app.refresh();
                                                }
                                            },
                                        }), children: "Apply reviewed setup" }), jsxRuntimeExports.jsx("button", { className: "text-button", onClick: () => app.navigate('help'), children: "Need help?" })] })] })) : (jsxRuntimeExports.jsx(Notice, { tone: "warning", children: "The setup check is not available. Choose Check again after reviewing the message above." }))), standardSetup && plan?.pro3_layout_saved ? (jsxRuntimeExports.jsx(Notice, { children: "Your saved Pro 3 layout handles Home + X when active. Skip the Steam mapping to avoid a second refresh when the controller connects." })) : usePro3 && !plan ? (jsxRuntimeExports.jsx(Notice, { children: "Check your Pro 3 layout before adding a Steam shortcut. It may already handle Home + X." })) : (!noHome(modelId) && jsxRuntimeExports.jsx(ShortcutTools, { compact: true, onStart: invalidateTrial })), jsxRuntimeExports.jsxs("div", { className: "wizard-actions", children: [jsxRuntimeExports.jsx("span", { children: "Continue whenever you\u2019re ready to test. Navigation makes no changes." }), jsxRuntimeExports.jsxs("button", { className: "button primary", onClick: () => chooseStep(4), children: ["Continue to testing ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] })] })] })), step === 4 && (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx(Heading, { eyebrow: "THE PART THAT COUNTS", title: "Give it a real-world try.", children: "Run these tests on the TV or monitor you\u2019ll play on. Check the picture and sound there, then record what happened." }), nativeBluetooth ? (jsxRuntimeExports.jsx(Notice, { title: "Test a fresh Bluetooth connection", children: "Check the controller input first. Leave it connected until the PC is asleep. Steady controller lights alone don\u2019t confirm wake. Reconnect the controller before saving results." })) : path !== 'wired' && (jsxRuntimeExports.jsxs(Notice, { title: "Turn the controller off before each wake test", children: ["Check input while the PC is awake. Putting the PC to sleep can leave the controller connected. ", target?.kind === 'usb' && 'Leave the receiver plugged in. ', "Follow the steps under Sleep & wake to test a fresh connection.", profile?.wake_launch && ' Watch for one TV refresh and Big Picture. Repeat with a keyboard wake and leave the controller off.'] })), usePro3 && target?.kind === 'usb' && (jsxRuntimeExports.jsx(Notice, { title: "Test your Pro 3 layout with the PC awake first", children: "Check A, B, X and Y in Steam. With a layout active, the first tap of Home (\u2665) refreshes the displays. Hold \u2665 and tap X to repeat and request Big Picture. A refresh can interrupt HDMI audio. Save your work before \u2665 + B puts the PC to sleep." })), profile && (jsxRuntimeExports.jsx(FirmwarePanel, { profile: profile }, app.profiles.revision)), jsxRuntimeExports.jsx(TrialTools, { target: target, modelId: modelId, path: path, pro3Profile: usePro3 && profile && targetKey(profile.binding) === targetKey(target)
                            ? profile.id : undefined, adapterProfile: viaAdapter(path) && profile && targetKey(profile.binding) === targetKey(target)
                            ? profile.id : undefined, onStart: invalidateTrial, onTrial: async () => {
                            if (selectedKey.current !== targetKey(target))
                                return;
                            await readHistory();
                        } }), jsxRuntimeExports.jsxs("section", { className: "panel observations", children: [jsxRuntimeExports.jsxs("div", { className: "section-heading", children: [jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("h2", { children: "What did you notice?" }), jsxRuntimeExports.jsx("p", { children: "Only your answers count as a passed physical test." })] }), jsxRuntimeExports.jsx("span", { className: "badge", children: profile?.nickname })] }), Object.keys(CHECKS).map((check) => (jsxRuntimeExports.jsxs("fieldset", { className: "observation-row", children: [jsxRuntimeExports.jsx("legend", { children: CHECKS[check] }), jsxRuntimeExports.jsx("div", { className: "answer-options", children: [
                                            { value: 'yes', label: 'Worked' },
                                            { value: 'no', label: 'Didn’t work' },
                                            { value: 'skip', label: 'Not tested' },
                                        ].map((answer) => (jsxRuntimeExports.jsxs("label", { className: `answer ${answers[check] === answer.value ? 'selected' : ''} ${answer.value}`, children: [jsxRuntimeExports.jsx("input", { type: "radio", name: `answer-${check}`, value: answer.value, checked: answers[check] === answer.value, onChange: () => {
                                                        setAnswers({ ...answers, [check]: answer.value });
                                                        setSavedAnswers(false);
                                                    } }), answer.label] }, answer.value))) }), verification?.latest[check] && (jsxRuntimeExports.jsxs("small", { className: "previous-result", children: ["Last recorded:", ' ', verification.latest[check]?.answer === 'yes'
                                                ? 'worked'
                                                : verification.latest[check]?.answer === 'no'
                                                    ? 'didn’t work'
                                                    : 'not tested', ' ', "\u00B7 ", dateLabel(verification.latest[check]?.date), verification.latest[check]?.stale ? ' · setup changed; recheck' : ''] }))] }, check))), jsxRuntimeExports.jsxs("div", { className: "button-row", children: [jsxRuntimeExports.jsxs("button", { className: "button primary", disabled: !app.canChange || !target || savedAnswers, onClick: () => {
                                            void saveObservations();
                                        }, children: [jsxRuntimeExports.jsx(Icon, { name: savedAnswers ? 'check' : 'history' }), savedAnswers ? 'Observations saved' : 'Save my observations'] }), jsxRuntimeExports.jsx("span", { className: "subtle", children: "Saved locally with a date and setup context." })] })] }), verification?.history.length ? (jsxRuntimeExports.jsxs("details", { className: "details", children: [jsxRuntimeExports.jsx("summary", { children: "Previous tests for this connection" }), jsxRuntimeExports.jsx(HistoryList, { items: verification.history })] })) : null, jsxRuntimeExports.jsxs("div", { className: "wizard-actions", children: [jsxRuntimeExports.jsx("span", { children: savedAnswers
                                    ? 'Your test notes are safely saved.'
                                    : 'You can finish without recording a pass.' }), jsxRuntimeExports.jsxs("button", { className: "button primary", onClick: () => chooseStep(5), children: ["Finish setup ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] })] })] })), step === 5 && (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsxs("section", { className: "finish-panel", children: [jsxRuntimeExports.jsx("div", { className: "finish-check", children: jsxRuntimeExports.jsx(Icon, { name: "check" }) }), jsxRuntimeExports.jsx("p", { className: "eyebrow", children: "MAKE YOURSELF COMFORTABLE" }), jsxRuntimeExports.jsxs("h1", { tabIndex: -1, "data-page-heading": true, children: ["All yours, ", profile?.nickname || 'player one', "."] }), jsxRuntimeExports.jsx("p", { children: "Your controller label and any applied settings are saved on this PC. Background helpers keep working when you close this tab." }), jsxRuntimeExports.jsx(ModelImage, { model: model, colorway: colorway }), jsxRuntimeExports.jsxs("div", { className: "button-row", children: [jsxRuntimeExports.jsxs("button", { className: "button primary", disabled: !app.canChange, onClick: async () => {
                                            invalidateTrial();
                                            await app.run('steam_launch', target ? { target } : {}, 'Open Steam Big Picture');
                                            if (selectedKey.current === targetKey(target))
                                                await readHistory();
                                        }, children: [jsxRuntimeExports.jsx(Icon, { name: "steam" }), "Open Steam"] }), jsxRuntimeExports.jsx("button", { className: "button secondary", onClick: () => app.navigate('home'), children: "Back home" })] }), jsxRuntimeExports.jsx("p", { className: "caption", children: "A saved setup is separate from a physical test. Review the observations below before relying on wake, picture, or audio." })] }), verification && (jsxRuntimeExports.jsxs("section", { className: "panel", children: [jsxRuntimeExports.jsxs("div", { className: "section-heading", children: [jsxRuntimeExports.jsx("h2", { children: "Your latest observations" }), jsxRuntimeExports.jsxs("button", { className: "text-button", onClick: () => chooseStep(4), children: ["Test again ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] })] }), Object.keys(verification.latest).length ? (jsxRuntimeExports.jsx(HistoryList, { items: Object.values(verification.latest).filter((item) => item !== undefined) })) : (jsxRuntimeExports.jsx("p", { className: "subtle", children: "No physical results have been recorded for this connection yet." })), target && (jsxRuntimeExports.jsxs("button", { className: "button secondary small", onClick: () => {
                                    void exportReport(app.client, target).catch(app.report);
                                }, children: [jsxRuntimeExports.jsx(Icon, { name: "download" }), "Download this connection\u2019s report"] }))] }))] }))] }));
}
function missingWakeSwitch(device) {
    return device.wakeup === 'unavailable' || device.wakeup === 'unsupported';
}
function receiverPath(device) {
    const path = Array.isArray(device.parents) ? device.parents.filter(object) : [];
    const hub = path.find((node) => node.kind === 'hub');
    const root = path.find((node) => node.kind === 'root');
    const direct = root && !hub && device.target.kind === 'usb' && /^\d+-\d+$/.test(device.target.port);
    return { hub, root, direct };
}
function Pro3WakeHint({ device }) {
    const { hub, direct } = receiverPath(device);
    if (hub)
        return (jsxRuntimeExports.jsx(Notice, { title: "Try a direct USB port", children: "Linux shows a hub and no wake switch for this receiver. Turn off any saved Pro 3 layout before moving it. Take the dongle out of the dock if needed and plug it directly into a USB data port on your PC case or motherboard. In Connect, choose Look again and set up the layout on the new port when you see Direct USB connection." }));
    if (direct)
        return (jsxRuntimeExports.jsx(Notice, { title: "This USB path is direct", children: "Linux shows no wake switch for this receiver. One PC woke during a Pro 3 test with shared hub wake enabled. Results depend on your PC. Before testing sleep, turn the controller off or dock it for 10 seconds." }));
    return jsxRuntimeExports.jsx("p", { children: "Linux shows no wake switch. Choose Look again in Connect to check the USB path." });
}
function ReceiverWake({ device, selected, busy, scan, review, }) {
    const app = useApp();
    const policy = device.wake_policy;
    const { hub, root, direct } = receiverPath(device);
    const active = Array.isArray(device.gamepads) && device.gamepads.length > 0;
    const available = policy?.manageable === true && device.wakeup === 'disabled' && policy.managed === false;
    const restore = policy?.managed === true &&
        policy.persistent === false &&
        policy.include_parents === false &&
        device.target.kind === 'usb' &&
        policy.managed_identity === device.target.id;
    return (jsxRuntimeExports.jsxs("section", { className: "panel", "aria-label": "Receiver wake", children: [jsxRuntimeExports.jsxs("div", { className: "section-heading", children: [jsxRuntimeExports.jsx("h2", { children: "Receiver wake" }), jsxRuntimeExports.jsx("button", { className: "text-button", disabled: busy, onClick: scan, children: "Check receiver wake" })] }), jsxRuntimeExports.jsxs("p", { "aria-live": "polite", children: [targetLabel(device.target), " \u00B7 ", active ? 'Gamepad detected' : 'No gamepad input', direct ? ' · Direct USB connection' : hub ? ' · Via hub ' + text(hub.port) : '', jsxRuntimeExports.jsx("br", {}), "Receiver wake \u00B7 ", text(device.wakeup, 'unknown'), root && ' · Shared root hub ' + text(root.port) + ' · ' + text(root.wakeup, 'unknown')] }), !active && (jsxRuntimeExports.jsx("p", { children: "To save a connection, turn on the pad, choose Look again and select its active receiver." })), !selected ? (jsxRuntimeExports.jsx(Notice, { tone: "warning", children: "The USB ID changed. Select the current receiver card to review it. Your saved layout still uses its original port and ID." })) : (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [missingWakeSwitch(device) ? (jsxRuntimeExports.jsx(Pro3WakeHint, { device: device })) : text(policy?.reason) ? (jsxRuntimeExports.jsx("p", { children: text(policy?.reason) })) : available ? (jsxRuntimeExports.jsx("p", { children: "Try this receiver alone. This leaves USB hubs and your saved connection unchanged." })) : device.wakeup === 'enabled' ? (jsxRuntimeExports.jsx("p", { children: "Wake is enabled. Test sleep separately to check whether the PC wakes." })) : (jsxRuntimeExports.jsx("p", { children: "Review the current policy in USB wake before changing it." })), (available || restore) && (jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !app.canChange || busy, onClick: () => review(restore), children: restore ? 'Review receiver restore' : 'Review receiver-only test' }))] }))] }));
}
function Pro3ButtonTest({ target, state, lock, }) {
    const app = useApp();
    const [session, setSession] = reactExports.useState(null);
    const [result, setResult] = reactExports.useState(null);
    const layout = state.current;
    reactExports.useEffect(() => {
        if (!session)
            return;
        lock(true);
        const { review } = session;
        const cutoff = session.until + 3000;
        let until = session.until;
        let stopped = false;
        let timer, watchdog;
        const finish = (last) => {
            if (stopped)
                return;
            stopped = true;
            setResult(last);
            setSession(null);
        };
        const lost = () => finish('lost');
        const poll = async () => {
            if (stopped)
                return;
            const sent = Date.now();
            try {
                const live = await app.client.read('pro3_check', { target });
                if (stopped)
                    return;
                const test = live.test;
                if (!test || live.test_review !== review || !live.running || live.problem ||
                    live.current !== layout || document.hidden || Date.now() - sent > 1500)
                    return lost();
                if (!test.ready || test.remaining <= 0)
                    return finish({ ...test, ready: false });
                if (Date.now() > cutoff)
                    return lost();
                // A delayed receipt or read must never extend the service's test window.
                until = Math.min(until, sent + test.remaining * 1000);
                const remaining = Math.max(0, Math.floor((until - Date.now()) / 1000));
                setResult({ ...test, remaining });
                window.clearTimeout(watchdog);
                watchdog = window.setTimeout(lost, 2000);
                // Leave room for a 1.5-second read within the two-second watchdog.
                timer = window.setTimeout(poll, 400);
            }
            catch {
                lost();
            }
        };
        document.addEventListener('visibilitychange', lost);
        watchdog = window.setTimeout(lost, 2000);
        void poll();
        return () => {
            stopped = true;
            window.clearTimeout(timer);
            window.clearTimeout(watchdog);
            document.removeEventListener('visibilitychange', lost);
            lock(false);
        };
    }, [session, app.client, target, layout, lock]);
    function review() {
        app.confirm({
            title: 'Test Home shortcuts for 20 seconds?',
            description: 'Close games and keep the controller connected. Wait for Ready before pressing buttons. Stop when prompted or if the connection drops.',
            summary: `${targetLabel(target)} · ${layout === 'switch' ? 'Nintendo Switch Pro' : 'XInput'}
PudgyPad pauses this layout’s TV refresh, Steam and sleep shortcuts during the test. Outside the test, Home + B can put the PC to sleep immediately.`,
            button: 'Start 20-second test',
            onConfirm: async () => {
                const until = Date.now() + 20000;
                const next = await app.run('pro3_test', { target, confirm: true, review: state.test_review }, 'Test Pro 3 buttons');
                // Operation receipts can be replayed. Only a fresh read can show Ready.
                if (next?.test?.ready && next.test_review && Date.now() < until)
                    setSession({ review: next.test_review, until });
                else
                    setResult('lost');
            },
        });
    }
    if (result === 'lost')
        return (jsxRuntimeExports.jsx(Notice, { tone: "warning", title: "Release the buttons. Test unconfirmed.", children: "Home + B may put the PC to sleep. Reconnect the controller and choose Check again." }));
    const complete = result?.home && result.refresh && result.suspend;
    const ready = result?.ready && result.remaining > 5 && !complete;
    return (jsxRuntimeExports.jsxs("section", { "aria-label": "Pro 3 button test", children: [jsxRuntimeExports.jsx("h3", { children: "Test Home shortcuts" }), result ? (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx(Notice, { tone: ready ? 'success' : 'warning', title: ready ? `Ready · ${result.remaining} seconds left` : 'Release all buttons now.', children: ready
                            ? 'Tap Home (♥) once. For each pair, hold ♥ and tap the face button within three seconds. Release both before the next pair.'
                            : result.ready
                                ? `${complete ? 'All three detected.' : 'The test is finishing.'} ${result.remaining} seconds left.`
                                : 'Test ended. Home + B can suspend the PC again. Wait a moment, then choose Check again for another test.' }), jsxRuntimeExports.jsx("dl", { className: "fact-list", "aria-live": "polite", children: [
                            ['Home (♥)', result.home],
                            [layout === 'switch' ? '♥ + X (top)' : '♥ + X (left)', result.refresh],
                            [layout === 'switch' ? '♥ + B (bottom)' : '♥ + B (right)', result.suspend],
                        ].map(([name, seen]) => (jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("dt", { children: name }), jsxRuntimeExports.jsx("dd", { children: seen ? 'Detected' : 'Not detected' })] }, name))) })] })) : session ? (jsxRuntimeExports.jsx("p", { children: "Keep buttons released while PudgyPad checks the connection." })) : state.test?.ready ? (jsxRuntimeExports.jsx("p", { children: "A test is already running. Release the buttons and choose Check again after it ends." })) : (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("p", { children: "Check the buttons without triggering this layout\u2019s shortcuts. Wait for Ready." }), jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !app.canChange, onClick: review, children: "Review button test" })] }))] }));
}
function Pro3Controls({ target, connected, onChange, }) {
    const app = useApp();
    const [state, setState] = reactExports.useState(null);
    const [busy, setBusy] = reactExports.useState(false);
    const [testing, setTesting] = reactExports.useState(false);
    const [checkError, setCheckError] = reactExports.useState('');
    const [toolsError, setToolsError] = reactExports.useState('');
    const generation = reactExports.useRef(0);
    const supported = target.kind === 'usb' && ['2dc8:310b', '2dc8:3109'].includes(target.id);
    const check = reactExports.useCallback(async () => {
        if (!supported)
            return;
        const id = ++generation.current;
        setBusy(true);
        setState(null);
        setCheckError('');
        try {
            const next = await app.client.read('pro3_check', { target });
            if (id === generation.current) {
                setState(next);
                if (!next.needs_evdev)
                    setToolsError('');
            }
        }
        catch (error) {
            if (id === generation.current)
                setCheckError(error instanceof Error ? error.message : 'Could not check the receiver.');
        }
        finally {
            if (id === generation.current)
                setBusy(false);
        }
    }, [supported, target, app.client]);
    reactExports.useEffect(() => {
        void check();
        return () => {
            generation.current++;
        };
    }, [check]);
    async function tools() {
        const id = ++generation.current;
        setBusy(true);
        setToolsError('');
        const reportFailure = (error) => {
            if (id === generation.current)
                setToolsError(error instanceof Error ? error.message : 'Could not verify the input tools.');
        };
        try {
            const plan = await app.client.read('dependencies_check', { features: ['pro3'] });
            if (id !== generation.current)
                return;
            if (plan.ready)
                return void check();
            if (!plan.can_install)
                return setToolsError(plan.summary);
            app.confirm({
                title: 'Install the Pro 3 input tools?',
                description: 'Review the system packages. Your desktop may ask for administrator approval.',
                summary: plan.summary,
                button: 'Install tools',
                onConfirm: async () => {
                    if (id !== generation.current)
                        return;
                    try {
                        // Keep the actual install error beside the receiver, even at TV zoom.
                        const result = await app.client.mutate('dependencies_install', { features: plan.features, review: plan.review, confirm: true }, 'Install Pro 3 tools');
                        if (id !== generation.current)
                            return;
                        if (!result.ready)
                            return setToolsError(result.summary || 'Input tools are still missing.');
                        await check();
                    }
                    catch (error) {
                        reportFailure(error);
                    }
                },
            });
        }
        catch (error) {
            reportFailure(error);
        }
        finally {
            if (id === generation.current)
                setBusy(false);
        }
    }
    function choose(layout) {
        const plan = state?.choices[layout];
        if (!plan)
            return;
        const id = generation.current;
        const off = layout === 'off';
        app.confirm({
            title: off ? 'Return to the receiver’s original input?' : 'Use this layout and Home shortcuts?',
            description: off
                ? 'Close your game before changing controllers.'
                : 'Save your game first. This takes over the selected gamepad and enables a sleep shortcut.',
            summary: plan.summary,
            button: off ? 'Turn off layout' : 'Apply layout',
            danger: !off,
            onConfirm: async () => {
                if (id !== generation.current)
                    return;
                onChange();
                const next = await app.run('pro3_apply', { target, layout, review: plan.review, confirm: true }, 'Update Pro 3 layout');
                if (id !== generation.current)
                    return;
                if (next)
                    setState(next);
                else
                    await check();
            },
        });
    }
    if (!supported)
        return (jsxRuntimeExports.jsx(Notice, { title: "Choose the 2.4 GHz receiver", children: "If Linux shows only a generic Switch Pro, fully exit Steam. Leave the rear switch on S/X, reconnect the receiver and power the controller back on. Choose Look again. Select the named Pro 3 receiver with controller input before reopening Steam. A generic Switch device cannot be identified safely." }));
    return (jsxRuntimeExports.jsxs("section", { className: "panel", "aria-label": "Pro 3 controls", children: [jsxRuntimeExports.jsxs("div", { className: "section-heading", children: [jsxRuntimeExports.jsx("h2", { children: "Pro 3 button layout" }), jsxRuntimeExports.jsx("button", { className: "text-button", disabled: busy || testing, onClick: () => void check(), children: "Check again" })] }), jsxRuntimeExports.jsxs("p", { className: "subtle", children: [targetLabel(target), state?.source && ' · Linux driver ' + state.source] }), busy && jsxRuntimeExports.jsx(Loader, { label: "Checking the receiver\u2026" }), checkError ? (jsxRuntimeExports.jsx("div", { role: "alert", children: jsxRuntimeExports.jsx(Notice, { tone: "warning", children: checkError }) })) : state?.needs_evdev && toolsError ? (jsxRuntimeExports.jsx("div", { role: "alert", children: jsxRuntimeExports.jsxs(Notice, { tone: "warning", title: "Check the Pro 3 input tools", children: [toolsError, app.canChange && (jsxRuntimeExports.jsxs("p", { children: ["If desktop installation fails, run ", jsxRuntimeExports.jsx("code", { children: "pudgypad deps --features pro3 --apply" }), ' ', "in a terminal as your desktop user. Then choose Check again."] }))] }) })) : state?.problem ? (jsxRuntimeExports.jsx(Notice, { tone: "warning", children: state.problem })) : null, state?.needs_evdev && (jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !app.canChange || busy, onClick: () => void tools(), children: "Review input tools" })), state && (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("p", { children: state.current === 'off'
                            ? 'Original input · no layout saved'
                            : (state.running ? 'Active' : 'Saved, waiting for input') +
                                ' · ' +
                                (state.current === 'switch' ? 'Nintendo Switch Pro' : 'XInput') }), state.choices.xinput && (jsxRuntimeExports.jsx("p", { children: "Choose where A goes. Nintendo puts A on the right and X on top. XInput puts A on the bottom and X on the left. Both use an Xbox-compatible virtual pad at login. The receiver firmware and Steam settings stay unchanged." })), jsxRuntimeExports.jsx("div", { className: "button-row", children: ['switch', 'xinput', 'off'].map((layout) => state.choices[layout] && (jsxRuntimeExports.jsx("button", { className: layout === state.current ? 'button primary' : 'button secondary', "aria-pressed": layout === state.current, disabled: !app.canChange || busy || testing || state.test?.ready ||
                                (layout === state.current && state.running), onClick: () => choose(layout), children: layout === 'switch' ? 'Nintendo Switch Pro' : layout === 'xinput' ? 'XInput' : 'Turn off layout' }, layout))) }), state.current !== 'off' && !testing && (jsxRuntimeExports.jsxs(Notice, { children: ["Outside a test, Home (\u2665) + B immediately suspends the PC. Home + X refreshes the TV and requests Big Picture.", state.current === 'switch' ? ' B is below, X is on top.' : ' B is on the right, X is on the left.', ' ', "After sleep, reconnect first. USB wake depends on your hardware. If Steam gets double presses, turn off the layout."] })), connected && state.running && !state.problem && state.current !== 'off' && (state.test_review && state.test ? (jsxRuntimeExports.jsx(Pro3ButtonTest, { target: target, state: state, lock: setTesting })) : (jsxRuntimeExports.jsx("p", { children: "To use the button test after updating PudgyPad, sign out of your desktop and back in." })))] }))] }));
}
function DeviceCard({ device, selected, choose, }) {
    return (jsxRuntimeExports.jsxs("article", { className: `device-card ${selected ? 'chosen' : ''}`, children: [jsxRuntimeExports.jsxs("button", { className: "device-select", "aria-pressed": selected, onClick: choose, children: [jsxRuntimeExports.jsx("span", { className: "device-icon", children: jsxRuntimeExports.jsx(Icon, { name: device.target.kind === 'usb' ? 'usb' : 'bluetooth' }) }), jsxRuntimeExports.jsxs("span", { children: [jsxRuntimeExports.jsx("strong", { children: deviceName(device) }), jsxRuntimeExports.jsx("small", { children: targetLabel(device.target) }), jsxRuntimeExports.jsx("span", { className: "subtle", children: device.target.kind === 'bluetooth'
                                    ? device.connected
                                        ? 'Connected'
                                        : 'Paired / discovered'
                                    : Array.isArray(device.gamepads) && device.gamepads.length
                                        ? 'Controller input detected'
                                        : text(device.kind, 'USB device') })] }), jsxRuntimeExports.jsx("span", { className: "choice-indicator", children: selected && jsxRuntimeExports.jsx(Icon, { name: "check" }) })] }), jsxRuntimeExports.jsx(Details, { title: "Connection details", value: { ...device, target: device.target } })] }));
}
function wirelessTest(modelId, pro3) {
    if (pro3) {
        return {
            before: 'Dock the controller for 10 seconds or turn it off. Check that the player lights go out.',
            after: 'Once the PC has been asleep for 20 seconds, lift the controller or restore its previous mode. Press Start if needed.',
        };
    }
    if (modelId.startsWith('nso-')) {
        const wake = modelId === 'nso-famicom'
            ? 'tap Start (or A on a controller without Start)'
            : noHome(modelId) ? 'tap Start' : 'press Home';
        return {
            before: 'Tap SYNC once on the controller. Holding it starts pairing. Wait for the player lights to go out.',
            after: `Once the PC has been asleep for 15 seconds, ${wake} to turn the controller back on.`,
        };
    }
    return {
        before: 'Note the current mode. Turn the controller off using its power switch or button and wait for its player lights to go out.',
        after: 'Once the PC has been asleep for 15 seconds, turn the controller back on in the same mode.',
    };
}
function TrialTools({ target, modelId, path, pro3Profile, adapterProfile, onStart, onTrial, }) {
    const app = useApp(), capabilities = statusPart(app.status, 'capabilities');
    const [checkingSleep, setCheckingSleep] = reactExports.useState(false);
    const [checkingHdmi, setCheckingHdmi] = reactExports.useState(false);
    const [hdmiReport, setHdmiReport] = reactExports.useState('');
    const checkHdmi = async () => {
        setCheckingHdmi(true);
        setHdmiReport('');
        try {
            const report = await app.client.read('display_diagnose');
            setHdmiReport(report.summary);
        }
        catch (error) {
            app.report(error);
        }
        finally {
            setCheckingHdmi(false);
        }
    };
    const pro3Sleep = pro3Profile && target?.kind === 'usb' && target.id === '2dc8:310b';
    const bluetoothSleep = target?.kind === 'bluetooth';
    const wakeTest = path === 'wired' ? null : wirelessTest(modelId, !!pro3Sleep);
    const bluetoothSteps = modelId.startsWith('nso-')
        ? 'If the player lights stay on once the PC is asleep, tap SYNC once and wait for them to go dark. Holding it starts pairing.'
        : 'Once the PC is asleep, turn the controller off if needed.';
    const sleepReview = reactExports.useRef(0);
    reactExports.useEffect(() => () => { sleepReview.current++; }, [target, pro3Profile]);
    const withTarget = target ? { target } : {};
    const runTrial = async (action, params, label) => {
        onStart();
        await app.run(action, { ...withTarget, ...params }, label);
        // The saved connection is unavailable while docked. Saving observations
        // reloads its history after the active receiver has returned.
        if (!params.idle_pro3_profile && !params.idle_adapter_profile)
            await onTrial();
    };
    const reviewSleep = async () => {
        const generation = ++sleepReview.current;
        let idle = false;
        const adapterSleep = adapterProfile && target?.kind === 'usb' && target.id === '2dc8:3106';
        if ((pro3Sleep || adapterSleep) && target?.kind === 'usb') {
            setCheckingSleep(true);
            try {
                const devices = await app.client.read('devices');
                if (generation !== sleepReview.current)
                    return;
                const receiver = devices.usb.find((item) => item.target.kind === 'usb' && item.target.port === target.port);
                const name = pro3Sleep ? 'Pro 3' : '8BitDo adapter';
                if (receiver?.target.kind !== 'usb' ||
                    (pro3Sleep && receiver.name?.toLowerCase() !== '8bitdo pro 3 receiver')) {
                    throw new Error(`Check the saved ${name} port in Connect before testing sleep.`);
                }
                idle = receiver.kind === 'receiver' && Array.isArray(receiver.gamepads) &&
                    receiver.gamepads.length === 0 && (pro3Sleep ? receiver.target.id === '2dc8:3109'
                    : receiver.target.id === '2dc8:3107' && receiver.name?.toLowerCase() === 'idle');
                if (!idle && receiver.target.id !== target.id)
                    throw new Error(`Wait for the ${name} receiver to settle, then try the sleep test again.`);
            }
            catch (error) {
                app.report(error);
                return;
            }
            finally {
                setCheckingSleep(false);
            }
        }
        app.confirm({
            title: 'Put this PC to sleep now?',
            description: 'Save your work and keep a keyboard or the PC’s power button handy. ' +
                (wakeTest ? (bluetoothSleep
                    ? `Stay connected until the PC sleeps. ${bluetoothSteps} ${wakeTest.after} `
                    : `Check that the controller is off before confirming. ${wakeTest.after} `) : '') +
                'Check whether the PC wakes before touching another device.',
            summary: idle && target?.kind === 'usb'
                ? `Idle ${pro3Sleep ? 'Pro 3' : 'adapter'} on USB ${target.port} · ${pro3Sleep ? '2dc8:3109' : '2dc8:3107'}. Keep the active connection saved as ${target.id}. Reconnect the pad before saving results.`
                : undefined,
            button: 'Save work done — sleep now',
            danger: true,
            onConfirm: async () => runTrial('suspend', idle && adapterSleep ? { confirm: true, idle_adapter_profile: adapterProfile } :
                idle ? { confirm: true, idle_pro3_profile: pro3Profile } : { confirm: true }, 'Test sleep and wake'),
        });
    };
    const resume = async () => {
        try {
            const settings = await app.client.read('settings_get');
            let review = null;
            if (settings.settings.REFRESH_DISPLAY_MODE === '1')
                review = await app.client.read('display_cycle_preview', {
                    output: settings.settings.KSCREEN_OUTPUT,
                    temporary: settings.settings.KSCREEN_TEMP_MODE,
                    ...(settings.settings.KSCREEN_RETURN_MODE
                        ? { expected: settings.settings.KSCREEN_RETURN_MODE }
                        : {}),
                });
            app.confirm({
                title: 'Test your saved resume routine?',
                description: 'This runs the current display and Steam routine without putting the PC to sleep.' +
                    (review
                        ? ` ${settings.hdmi_warning}`
                        : ' The display may briefly go dark and HDMI audio may be interrupted.'),
                summary: review?.summary,
                button: review ? 'Accept HDMI risk & test' : 'Run saved resume routine',
                danger: !!review,
                onConfirm: async () => runTrial('resume_test', {
                    confirm: true,
                    revision: settings.settings_revision,
                    ...(review ? { display_review: review.review, accept_hdmi_risk: true } : {}),
                }, 'Test saved resume routine'),
            });
        }
        catch (error) {
            app.report(error);
        }
    };
    return (jsxRuntimeExports.jsxs("div", { className: "trial-grid", children: [jsxRuntimeExports.jsxs("section", { className: "panel trial-card", children: [jsxRuntimeExports.jsx(Icon, { name: "steam" }), jsxRuntimeExports.jsx("h3", { children: "Controller input" }), jsxRuntimeExports.jsx("p", { children: "Open Steam and check the buttons, sticks, and player order for your controller." }), jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !app.canChange, onClick: () => {
                            void runTrial('steam_launch', {}, 'Open Steam Big Picture');
                        }, children: "Open Steam Big Picture" }), jsxRuntimeExports.jsx("button", { className: "text-button", disabled: !app.canChange, onClick: () => {
                            void runTrial('steam_controller_settings', {}, 'Open Steam controller settings');
                        }, children: "Open Steam controller settings" })] }), jsxRuntimeExports.jsxs("section", { className: "panel trial-card", children: [jsxRuntimeExports.jsx(Icon, { name: "tv" }), jsxRuntimeExports.jsx("h3", { children: "Picture & sound" }), jsxRuntimeExports.jsx("p", { children: "Check the HDMI connection and the last 15 minutes of local logs without refreshing the screens." }), jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: checkingHdmi, onClick: () => void checkHdmi(), children: checkingHdmi ? 'Checking HDMI and audio…' : 'Check HDMI and audio' }), jsxRuntimeExports.jsx("div", { role: "status", "aria-label": "HDMI and audio snapshot", children: hdmiReport && hdmiReport.split('\n').map((line, index) => line && jsxRuntimeExports.jsx("p", { children: line }, index)) }), jsxRuntimeExports.jsx("p", { children: "If you\u2019ve heard a loud pop, isolate the audio equipment before testing a refresh. Mute may not help." }), jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !app.canChange || capabilities.refresh_display === false, onClick: () => app.confirm({
                            title: 'Briefly refresh your displays?',
                            description: 'All displays may go dark briefly and HDMI audio may be interrupted. Keep a keyboard or the PC’s controls within reach.',
                            button: 'Refresh displays',
                            onConfirm: async () => runTrial('refresh_display', { confirm: true }, 'Test display refresh'),
                        }), children: "Test display refresh" }), jsxRuntimeExports.jsx("button", { className: "text-button", disabled: !app.canChange, onClick: () => {
                            void resume();
                        }, children: "Test saved resume routine" }), capabilities.refresh_display === false && (jsxRuntimeExports.jsx("small", { children: "Display refresh requires a supported active Plasma Wayland session." }))] }), jsxRuntimeExports.jsxs("section", { className: "panel trial-card", children: [jsxRuntimeExports.jsx(Icon, { name: "power" }), jsxRuntimeExports.jsx("h3", { children: "Sleep & wake" }), bluetoothSleep && wakeTest ? (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx("p", { children: "Keep the controller connected when you choose Test sleep & wake so PudgyPad can verify it." }), jsxRuntimeExports.jsxs("p", { children: [bluetoothSteps, " ", wakeTest.after, " Check the PC lights or fans before touching the keyboard."] })] })) : wakeTest ? (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsxs("p", { children: [jsxRuntimeExports.jsx("strong", { children: "Before sleep" }), " \u2014 ", wakeTest.before, " Then choose Test sleep & wake."] }), jsxRuntimeExports.jsxs("p", { children: [jsxRuntimeExports.jsx("strong", { children: "Wake the PC" }), " \u2014 ", wakeTest.after, " Check the PC lights or fans first.", pro3Sleep && ' Once awake, wait for a steady light and give the layout a few seconds to reconnect before tapping ♥.'] })] })) : (jsxRuntimeExports.jsx("p", { children: "Leave the cable connected. Put the PC to sleep, then try waking it with this controller. Keep another way to wake it nearby." })), jsxRuntimeExports.jsx("button", { className: "button secondary", disabled: !app.canChange || !target || checkingSleep, onClick: () => void reviewSleep(), children: checkingSleep ? 'Checking receiver…' : 'Test sleep & wake' }), wakeTest && !bluetoothSleep && (jsxRuntimeExports.jsx("small", { children: "If the saved connection disappears, use Sleep from the desktop. Reconnect before saving results." }))] })] }));
}

class ErrorBoundary extends reactExports.Component {
    state = { failed: false };
    static getDerivedStateFromError() {
        return { failed: true };
    }
    render() {
        return this.state.failed ? (jsxRuntimeExports.jsxs("main", { className: "fatal", children: [jsxRuntimeExports.jsx("img", { src: "/assets/8bitdo-linux-icon.png", width: "72", alt: "" }), jsxRuntimeExports.jsx("h1", { children: "Let\u2019s reopen PudgyPad." }), jsxRuntimeExports.jsx("p", { children: "The page could not finish displaying. Your saved setup is kept by the local app. Reload to check any previous request before trying again." }), jsxRuntimeExports.jsx("button", { className: "button primary", onClick: () => location.reload(), children: "Reload this page" })] })) : (this.props.children);
    }
}
const nav = [
    { id: 'home', label: 'Home', icon: 'home' },
    { id: 'controllers', label: 'My controllers', icon: 'controller' },
    { id: 'bluetooth', label: 'Bluetooth', icon: 'bluetooth' },
    { id: 'settings', label: 'Settings', icon: 'settings' },
    { id: 'history', label: 'Test history', icon: 'history' },
    { id: 'help', label: 'Help & recovery', icon: 'help' },
];
const zoomLevels = ['100', '125', '150', '200'];
const defaultZoom = '200';
function initialZoom() {
    try {
        const value = localStorage.getItem('button-buddy.browser.zoom');
        return zoomLevels.includes(value || '') ? value : defaultZoom;
    }
    catch {
        return defaultZoom;
    }
}
function App({ client, session }) {
    const connection = reactExports.useSyncExternalStore(client.subscribe, client.getSnapshot);
    const [view, setView] = reactExports.useState('home'), [selected, setSelected] = reactExports.useState(null), [target, setTarget] = reactExports.useState(null);
    const [catalog, setCatalog] = reactExports.useState(null), [profiles, setProfiles] = reactExports.useState({ profiles: [], revision: '' }), [status, setStatus] = reactExports.useState(null);
    const [starting, setStarting] = reactExports.useState(true), [error, setError] = reactExports.useState(null), [message, setMessage] = reactExports.useState(null);
    const [confirmation, setConfirmation] = reactExports.useState(null), [editing, setEditing] = reactExports.useState(null), [zoom, setZoom] = reactExports.useState(initialZoom), [helpOpen, setHelpOpen] = reactExports.useState(false);
    const [refreshing, setRefreshing] = reactExports.useState(false);
    const back = reactExports.useRef(() => { });
    const pageHasLoaded = reactExports.useRef(false);
    const report = reactExports.useCallback((error) => {
        setError(error instanceof Error
            ? error.message
            : 'The app could not complete that request. Refresh the current state and try again.');
    }, []);
    const notify = reactExports.useCallback((value) => {
        setMessage(value);
        setError(null);
    }, []);
    const refreshProfiles = reactExports.useCallback(async () => {
        const data = await client.read('profiles');
        setProfiles(data);
    }, [client]);
    const refresh = reactExports.useCallback(async () => {
        setRefreshing(true);
        try {
            const results = await Promise.allSettled([
                client.read('status').then(setStatus),
                client.read('catalog').then(setCatalog),
                refreshProfiles(),
            ]);
            const failure = results.find((result) => result.status === 'rejected');
            if (failure?.status === 'rejected')
                report(failure.reason);
            else
                setError(null);
        }
        finally {
            setRefreshing(false);
        }
    }, [client, refreshProfiles, report]);
    const navigate = reactExports.useCallback((next, profile) => {
        setView(next);
        setError(null);
        setMessage(null);
        setHelpOpen(false);
        if (profile !== undefined) {
            setSelected(profile);
            if (profile?.binding)
                setTarget(profile.binding);
        }
        if (next !== view)
            history.pushState({ view: next }, '', location.pathname + location.search);
        window.scrollTo({ top: 0, behavior: 'instant' });
    }, [view]);
    const run = reactExports.useCallback(async (action, parameters = {}, label = 'Update setup') => {
        setError(null);
        setMessage(null);
        try {
            const result = await client.mutate(action, parameters, label);
            if (object(result) && typeof result.message === 'string')
                setMessage(result.message);
            return result;
        }
        catch (error) {
            report(error);
            return null;
        }
    }, [client, report]);
    reactExports.useEffect(() => {
        let mounted = true;
        void session
            .then(async () => {
            if (!mounted)
                return;
            await refresh();
            const recovered = await client.reconcile();
            if (recovered.some((item) => item.result || item.error))
                await refresh();
            if (recovered.some((item) => item.result))
                setMessage('A previous request finished. Review the current setup before continuing.');
            const problem = recovered.find((item) => item.error);
            if (problem?.error)
                setError(problem.error);
        })
            .catch(report)
            .finally(() => {
            if (mounted)
                setStarting(false);
        });
        return () => {
            mounted = false;
        };
    }, [client, session, refresh, report, notify]);
    reactExports.useEffect(() => {
        const listener = (event) => {
            if (!event.key || event.key.startsWith('button-buddy.browser.operation.'))
                client.reloadPending();
        };
        window.addEventListener('storage', listener);
        return () => window.removeEventListener('storage', listener);
    }, [client]);
    reactExports.useEffect(() => {
        const pop = (event) => {
            const candidate = object(event.state) ? event.state.view : 'home';
            setView(nav.some((item) => item.id === candidate) || candidate === 'setup'
                ? candidate
                : 'home');
        };
        window.addEventListener('popstate', pop);
        return () => window.removeEventListener('popstate', pop);
    }, []);
    reactExports.useEffect(() => {
        back.current = () => {
            if (view === 'setup')
                window.dispatchEvent(new Event('button-buddy-back'));
            else if (view !== 'home')
                navigate('home');
        };
    }, [view, navigate]);
    reactExports.useEffect(() => installNavigation(() => back.current()), []);
    reactExports.useEffect(() => {
        const shortcuts = (event) => {
            if (event.key === 'F1') {
                event.preventDefault();
                setHelpOpen(true);
                return;
            }
            if (!event.ctrlKey || !event.shiftKey || event.altKey || event.metaKey)
                return;
            if (['+', '=', '-', '_', '0'].includes(event.key) ||
                ['Equal', 'Minus', 'Digit0'].includes(event.code)) {
                event.preventDefault();
                setZoom((current) => event.key === '0' || event.code === 'Digit0'
                    ? defaultZoom
                    : zoomLevels[Math.max(0, Math.min(zoomLevels.length - 1, zoomLevels.indexOf(current) +
                        (event.key === '-' || event.key === '_' || event.code === 'Minus' ? -1 : 1)))]);
            }
        };
        window.addEventListener('keydown', shortcuts);
        return () => window.removeEventListener('keydown', shortcuts);
    }, [navigate]);
    reactExports.useEffect(() => {
        document.documentElement.dataset.zoom = zoom;
        try {
            localStorage.setItem('button-buddy.browser.zoom', zoom);
        }
        catch {
            /* The current page can still zoom. */
        }
    }, [zoom]);
    reactExports.useEffect(() => {
        if (starting)
            return;
        // Loading must not steal a control the user already chose with a keyboard or gamepad.
        if (pageHasLoaded.current || document.activeElement === document.body)
            document.querySelector('[data-page-heading]')?.focus({ preventScroll: true });
        pageHasLoaded.current = true;
    }, [view, starting]);
    const canChange = connection.connection === 'ready' &&
        !connection.pending.length &&
        !connection.storageProblem &&
        !connection.recoveryProblem &&
        !starting;
    const context = {
        client,
        connection,
        canChange,
        catalog,
        profiles,
        status,
        selected,
        target,
        setTarget,
        navigate,
        refresh,
        refreshProfiles,
        run,
        report,
        message: notify,
        confirm: setConfirmation,
    };
    return (jsxRuntimeExports.jsxs(AppContext.Provider, { value: context, children: [jsxRuntimeExports.jsx("a", { className: "skip-link", href: "#main", children: "Skip to main content" }), jsxRuntimeExports.jsxs("div", { className: "app-shell", children: [jsxRuntimeExports.jsxs("aside", { className: "sidebar", "aria-label": "Main navigation", children: [jsxRuntimeExports.jsxs("button", { className: "brand", onClick: () => navigate('home'), "aria-label": "PudgyPad home", children: [jsxRuntimeExports.jsx("img", { src: "/assets/8bitdo-linux-icon.png", width: "46", height: "46", alt: "" }), jsxRuntimeExports.jsxs("span", { children: ["Pudgy", jsxRuntimeExports.jsx("span", { className: "brand-pad", children: "Pad" })] })] }), jsxRuntimeExports.jsx("div", { className: "nav-label", children: "MAKE YOURSELF AT HOME" }), jsxRuntimeExports.jsx("nav", { children: nav.map((item) => (jsxRuntimeExports.jsxs("button", { className: `nav-item ${view === item.id || (view === 'setup' && item.id === 'controllers') ? 'selected' : ''}`, "aria-label": item.label, title: item.label, "aria-current": view === item.id ? 'page' : undefined, onClick: () => navigate(item.id), children: [jsxRuntimeExports.jsx(Icon, { name: item.icon }), jsxRuntimeExports.jsx("span", { children: item.label }), item.id === 'controllers' && profiles.profiles.length > 0 && (jsxRuntimeExports.jsx("span", { className: "nav-count", children: profiles.profiles.length }))] }, item.id))) }), jsxRuntimeExports.jsxs("div", { className: "sidebar-foot", children: [jsxRuntimeExports.jsxs("div", { className: "local-mark", children: [jsxRuntimeExports.jsx(Icon, { name: "shield" }), jsxRuntimeExports.jsxs("span", { children: ["At home on this PC", jsxRuntimeExports.jsx("small", { children: "No account. No cloud." })] })] }), jsxRuntimeExports.jsxs("p", { children: ["Less tinkering.", jsxRuntimeExports.jsx("br", {}), "More gaming."] }), jsxRuntimeExports.jsxs("span", { className: "version", children: ["PudgyPad ", text(status?.version, '')] })] })] }), jsxRuntimeExports.jsxs("div", { className: "workspace", children: [jsxRuntimeExports.jsxs("div", { className: "topbar", children: [jsxRuntimeExports.jsx("span", { className: `connection-dot ${connection.connection}` }), jsxRuntimeExports.jsx("span", { className: "connection-label", children: connection.connection === 'ready'
                                            ? 'Connected to this PC'
                                            : connection.connection === 'connecting'
                                                ? 'Opening local session'
                                                : connection.connection === 'expired'
                                                    ? 'Session ended'
                                                    : 'Waiting for this PC' }), jsxRuntimeExports.jsxs("div", { className: "topbar-actions", children: [jsxRuntimeExports.jsxs("label", { className: "zoom-control", children: [jsxRuntimeExports.jsx("span", { children: "Size" }), jsxRuntimeExports.jsxs("select", { "aria-label": "Interface size", value: zoom, onChange: (event) => setZoom(event.target.value), children: [jsxRuntimeExports.jsx("option", { value: "100", children: "100%" }), jsxRuntimeExports.jsx("option", { value: "125", children: "125%" }), jsxRuntimeExports.jsx("option", { value: "150", children: "150%" }), jsxRuntimeExports.jsx("option", { value: "200", children: "200%" })] })] }), jsxRuntimeExports.jsx("button", { className: "icon-button", "aria-label": "Refresh current state", disabled: refreshing || starting, onClick: () => {
                                                    void refresh();
                                                }, children: jsxRuntimeExports.jsx(Icon, { name: "refresh", className: refreshing ? 'spin' : '' }) })] })] }), jsxRuntimeExports.jsxs("main", { id: "main", className: "main-content", children: [connection.connection === 'expired' && (jsxRuntimeExports.jsx(Notice, { tone: "warning", title: "Reopen PudgyPad from your launcher.", children: "This tab\u2019s local session has ended. Your setup and pending request IDs are saved; opening the app again reconnects safely." })), error && (jsxRuntimeExports.jsxs("div", { className: "alert error", role: "alert", children: [jsxRuntimeExports.jsx(Icon, { name: "warning" }), jsxRuntimeExports.jsx("span", { children: error }), jsxRuntimeExports.jsx("button", { className: "icon-button", "aria-label": "Dismiss message", onClick: () => setError(null), children: jsxRuntimeExports.jsx(Icon, { name: "close" }) })] })), message && (jsxRuntimeExports.jsxs("div", { className: "alert success", role: "status", children: [jsxRuntimeExports.jsx(Icon, { name: "check" }), jsxRuntimeExports.jsx("span", { children: message }), jsxRuntimeExports.jsx("button", { className: "icon-button", "aria-label": "Dismiss success message", onClick: () => setMessage(null), children: jsxRuntimeExports.jsx(Icon, { name: "close" }) })] })), !starting && (jsxRuntimeExports.jsx(PendingRequests, { state: connection, client: client, refresh: refresh, report: report })), starting ? (jsxRuntimeExports.jsx(Loader, { label: "Getting your controllers and settings ready\u2026" })) : view === 'setup' ? (jsxRuntimeExports.jsx(Wizard, {}, selected?.id || 'new')) : view === 'settings' ? (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [profiles.profiles.some((item) => item.wake_launch) && (jsxRuntimeExports.jsx(Notice, { title: "Controller wake is selected", children: "Your resume helper waits for a linked controller with automatic launch turned on. To restore the usual display and Steam routine, turn off automatic launch for each controller in My controllers \u2192 Edit \u2192 Controller wake & shortcuts." })), jsxRuntimeExports.jsx(SettingsPage, {})] })) : view === 'bluetooth' ? (jsxRuntimeExports.jsx(BluetoothPage, {})) : view === 'history' ? (jsxRuntimeExports.jsx(HistoryPage, {})) : view === 'help' ? (jsxRuntimeExports.jsx(HelpPage, {})) : view === 'controllers' ? (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsx(Heading, { eyebrow: "YOUR PLAYERS", title: "A controller for everyone.", actions: jsxRuntimeExports.jsxs("button", { className: "button primary", disabled: !catalog, onClick: () => navigate('setup', null), children: [jsxRuntimeExports.jsx(Icon, { name: "plus" }), "Add a controller"] }), children: "Make each controller easy to find. Keep its setup and test results together." }), jsxRuntimeExports.jsx(ProfileGrid, { profiles: profiles, catalog: catalog, open: (profile) => navigate('setup', profile), edit: setEditing })] })) : (jsxRuntimeExports.jsx(Home, { status: status, profiles: profiles, catalog: catalog, navigate: navigate, edit: setEditing }))] }), jsxRuntimeExports.jsxs("footer", { className: "page-footer", children: [jsxRuntimeExports.jsxs("span", { children: [jsxRuntimeExports.jsx("kbd", { children: "Tab" }), " or arrow keys to move ", jsxRuntimeExports.jsx("span", { className: "footer-dot", children: "\u00B7" }), ' ', jsxRuntimeExports.jsx("kbd", { children: "Enter" }), " to choose"] }), jsxRuntimeExports.jsx("span", { children: "Controller: D-pad \u00B7 A select \u00B7 B back" })] })] })] }), confirmation && (jsxRuntimeExports.jsx(ConfirmDialog, { request: confirmation, onClose: () => setConfirmation(null) }, confirmation.title)), editing && (jsxRuntimeExports.jsx(ProfileEditor, { profile: editing, update: setEditing, catalog: catalog, revision: profiles.revision, canChange: canChange, run: run, refresh: refreshProfiles, close: () => setEditing(null), confirm: setConfirmation })), helpOpen && jsxRuntimeExports.jsx(HelpDialog, { close: () => setHelpOpen(false) })] }));
}
function HelpDialog({ close }) {
    const dialog = reactExports.useRef(null);
    reactExports.useEffect(() => {
        const active = document.activeElement;
        dialog.current?.showModal();
        return () => {
            dialog.current?.close();
            active?.focus();
        };
    }, []);
    return (jsxRuntimeExports.jsxs("dialog", { ref: dialog, className: "help-dialog", "aria-label": "Help & recovery", onCancel: (event) => {
            event.preventDefault();
            close();
        }, children: [jsxRuntimeExports.jsxs("div", { className: "help-dialog-top", children: [jsxRuntimeExports.jsx("strong", { children: "Help & recovery" }), jsxRuntimeExports.jsxs("button", { className: "button secondary small", autoFocus: true, onClick: close, children: ["Close help ", jsxRuntimeExports.jsx(Icon, { name: "close" })] })] }), jsxRuntimeExports.jsx("p", { children: "For built-in Bluetooth, choose Connect \u2192 PC Bluetooth in setup. Pair the controller there, then check its wake permission and the radio\u2019s USB wake setting separately." }), jsxRuntimeExports.jsx("p", { children: "With a USB receiver, turn the controller off before each wake test and leave the receiver plugged in. With PC Bluetooth, keep the controller connected until the PC sleeps, then turn it off if needed. On Nintendo Switch Online controllers, tap SYNC once and release it. Holding it starts pairing. Once the PC is asleep, turn the controller back on in the same mode." }), jsxRuntimeExports.jsx("p", { children: "To use a controller without Home, try Start to reconnect. In My controllers, choose Edit \u2192 Controller wake & shortcuts to review launch options. Open Firmware & updates to check a linked device. Only the PC and adapter can wake the system. The shortcuts work while Linux is awake." }), jsxRuntimeExports.jsx("p", { children: "To repeat a TV refresh, open TV & Steam or Settings \u2192 TV refresh shortcut. Preview the PudgyPad community layout for Ctrl+Alt+Shift+R, or set up one button manually to keep your other Guide chords. An active Pro 3 layout already handles Home + X." }), jsxRuntimeExports.jsx("p", { children: "In TV & Steam or Settings, choose Console setup to review or undo startup, pointer and screen lock changes. Manage automatic login in KDE Login Screen. Keep login and locking protection on shared PCs." }), jsxRuntimeExports.jsx("p", { children: "To use Plex in Big Picture, choose Review Plex HTPC in Console setup. Exit Steam before changing the shortcut, artwork or controls. Select the Plex template in Steam to use it." }), jsxRuntimeExports.jsx("p", { children: "In Settings \u2192 Quiver layouts, choose the game and how your NSO Nintendo 64 controller connects. For Bluetooth, pair it with the PC first. Choose Check Quiver. An 8BitDo adapter in XInput mode also needs you to follow the button prompts. Copy the flags into the game\u2019s launch options in Quiver. Remove the copied flags to undo the layout." }), jsxRuntimeExports.jsx(HelpPage, {})] }));
}
function PendingRequests({ state, client, refresh, report, }) {
    const [checking, setChecking] = reactExports.useState(false);
    const check = async () => {
        setChecking(true);
        try {
            const outcomes = await client.reconcile();
            const problem = outcomes.find((item) => item.error);
            await refresh();
            if (problem?.error)
                report(new Error(problem.error));
        }
        catch (error) {
            report(error);
        }
        finally {
            setChecking(false);
        }
    };
    if (!state.pending.length && !state.storageProblem && !state.recoveryProblem)
        return null;
    return (jsxRuntimeExports.jsxs("section", { className: "pending-panel", "aria-label": "Requests awaiting confirmation", children: [jsxRuntimeExports.jsxs("div", { className: "section-heading", children: [jsxRuntimeExports.jsxs("h2", { children: [jsxRuntimeExports.jsx(Icon, { name: "history" }), "Let\u2019s check where we left off."] }), jsxRuntimeExports.jsx("button", { className: "button secondary small", disabled: checking || state.connection === 'expired', onClick: () => {
                            void check();
                        }, children: checking ? 'Checking…' : 'Check request status' })] }), state.recoveryProblem && (jsxRuntimeExports.jsx("p", { role: "alert", children: "The local request history needs another check before changes can be made. Choose Check request status to reconnect safely." })), state.storageProblem && (jsxRuntimeExports.jsx("p", { role: "alert", children: "A saved request ID could not be read. Your settings have been preserved. Review this browser\u2019s site storage with the troubleshooting guide before sending another change." })), state.pending.map((item) => (jsxRuntimeExports.jsxs("div", { className: "pending-row", children: [jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("strong", { children: item.label }), jsxRuntimeExports.jsx("p", { children: item.state === 'queued'
                                    ? 'Waiting for the app…'
                                    : item.state === 'running'
                                        ? 'Working on this PC…'
                                        : item.state === 'checking'
                                            ? 'Checking a previous request. It will not be repeated.'
                                            : 'The outcome is unknown. Review the current setup before making another change.' }), item.message && jsxRuntimeExports.jsx("p", { children: item.message }), jsxRuntimeExports.jsxs("details", { children: [jsxRuntimeExports.jsx("summary", { children: "Request details" }), jsxRuntimeExports.jsx("code", { children: item.id })] })] }), ['outcome_unknown', 'not_found'].includes(item.state) && (jsxRuntimeExports.jsx("button", { className: "button secondary small", onClick: async () => {
                            try {
                                await refresh();
                                await client.acknowledge(item.id);
                            }
                            catch (error) {
                                report(error);
                            }
                        }, children: "I reviewed the current setup" }))] }, item.id)))] }));
}
function ProfileGrid({ profiles, catalog, open, edit, }) {
    return profiles.profiles.length ? (jsxRuntimeExports.jsx("div", { className: "profile-grid", children: profiles.profiles.map((profile) => (jsxRuntimeExports.jsx(ProfileCard, { profile: profile, model: catalog?.controllers.find((item) => item.id === profile.model_id), onOpen: () => open(profile), onEdit: () => edit(profile) }, profile.id))) })) : (jsxRuntimeExports.jsx(Empty, { title: "Your next game starts here.", children: "Add a controller to give it a name, find its connection, and set up the way you play." }));
}
function Home({ status, profiles, catalog, navigate, edit, }) {
    const listener = serviceState(status, 'listener'), receiver = serviceState(status, 'receiver'), startup = statusPart(status, 'startup');
    return (jsxRuntimeExports.jsxs(jsxRuntimeExports.Fragment, { children: [jsxRuntimeExports.jsxs("section", { className: "hero", children: [jsxRuntimeExports.jsxs("div", { className: "hero-copy", children: [jsxRuntimeExports.jsx("p", { className: "eyebrow", children: "GOOD TO BE HOME" }), jsxRuntimeExports.jsxs("h1", { tabIndex: -1, "data-page-heading": true, children: ["Your couch.", jsxRuntimeExports.jsx("br", {}), "Your controller.", jsxRuntimeExports.jsx("br", {}), jsxRuntimeExports.jsx("span", { children: "Your way." })] }), jsxRuntimeExports.jsx("p", { children: "A few simple steps to make your Linux gaming PC feel right at home." }), jsxRuntimeExports.jsxs("button", { className: "button primary large", disabled: !catalog, onClick: () => navigate('setup', null), children: ["Set up a controller ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] }), jsxRuntimeExports.jsx("span", { className: "hero-note", children: "Your setup stays on this PC." })] }), jsxRuntimeExports.jsxs("div", { className: "hero-art", children: [jsxRuntimeExports.jsx("div", { className: "hero-halo" }), jsxRuntimeExports.jsx("div", { className: "mascot-frame", children: jsxRuntimeExports.jsx("img", { src: "/assets/mascot/dad.png", alt: "Pudgy holding his controller", width: "1774", height: "887" }) }), jsxRuntimeExports.jsxs("div", { className: "hero-caption", children: [jsxRuntimeExports.jsx("span", { className: "sparkle", children: "\u2726" }), " Less tinkering. More gaming."] })] })] }), jsxRuntimeExports.jsxs("div", { className: "health-strip", children: [jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("span", { className: `status-orb ${receiver.active ? 'good' : ''}` }), jsxRuntimeExports.jsxs("span", { children: [jsxRuntimeExports.jsx("strong", { children: "Controller shortcut" }), jsxRuntimeExports.jsx("small", { children: receiver.active ? 'Running in the background' : 'Ready to set up' })] })] }), jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("span", { className: `status-orb ${listener.active ? 'good' : ''}` }), jsxRuntimeExports.jsxs("span", { children: [jsxRuntimeExports.jsx("strong", { children: "Resume helper" }), jsxRuntimeExports.jsx("small", { children: listener.active ? 'Listening for wake' : 'Not running' })] })] }), jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx(Icon, { name: "shield" }), jsxRuntimeExports.jsxs("span", { children: [jsxRuntimeExports.jsx("strong", { children: "Saved for next time" }), jsxRuntimeExports.jsx("small", { children: startup.enabled === true ? 'Login recovery enabled' : 'Set up when you’re ready' })] })] })] }), Array.isArray(status?.warnings) && status.warnings.length > 0 && (jsxRuntimeExports.jsxs(Notice, { tone: "warning", title: "Something needs a look.", children: [jsxRuntimeExports.jsx("p", { children: status.warnings.filter((value) => typeof value === 'string').join(' ') }), jsxRuntimeExports.jsxs("button", { className: "text-button", onClick: () => navigate('help'), children: ["Open help & recovery ", jsxRuntimeExports.jsx(Icon, { name: "arrow" })] })] })), jsxRuntimeExports.jsxs("section", { children: [jsxRuntimeExports.jsxs("div", { className: "section-heading", children: [jsxRuntimeExports.jsxs("div", { children: [jsxRuntimeExports.jsx("p", { className: "eyebrow", children: "PICK UP AND PLAY" }), jsxRuntimeExports.jsx("h2", { children: "Your controllers" })] }), jsxRuntimeExports.jsxs("button", { className: "text-button", onClick: () => navigate('controllers'), children: ["See all ", jsxRuntimeExports.jsx(Icon, { name: "chevron" })] })] }), jsxRuntimeExports.jsx(ProfileGrid, { profiles: { ...profiles, profiles: profiles.profiles.slice(0, 4) }, catalog: catalog, open: (profile) => navigate('setup', profile), edit: edit })] }), jsxRuntimeExports.jsx("div", { className: "tool-grid", children: [
                    {
                        view: 'bluetooth',
                        icon: 'bluetooth',
                        title: 'Go wireless',
                        body: 'Find and pair a Bluetooth controller.',
                    },
                    {
                        view: 'settings',
                        icon: 'tv',
                        title: 'Make it yours',
                        body: 'Steam, TV, and your preferred routine.',
                    },
                    {
                        view: 'help',
                        icon: 'help',
                        title: 'A little help?',
                        body: 'Check your setup and get back to play.',
                    },
                ].map((tool) => (jsxRuntimeExports.jsxs("button", { className: "tool-card", onClick: () => navigate(tool.view), children: [jsxRuntimeExports.jsx("span", { className: "tool-icon", children: jsxRuntimeExports.jsx(Icon, { name: tool.icon }) }), jsxRuntimeExports.jsx("strong", { children: tool.title }), jsxRuntimeExports.jsx("span", { children: tool.body }), jsxRuntimeExports.jsx(Icon, { name: "arrow" })] }, tool.view))) })] }));
}
function ProfileEditor({ profile, update, catalog, revision, canChange, run, refresh, close, confirm, }) {
    const dialog = reactExports.useRef(null), [nickname, setNickname] = reactExports.useState(profile.nickname), [colorway, setColorway] = reactExports.useState(profile.colorway || ''), [color, setColor] = reactExports.useState(profile.color), [player, setPlayer] = reactExports.useState(profile.preferred_player?.toString() || ''), [observed, setObserved] = reactExports.useState(profile.steam_player?.toString() || '');
    const model = catalog?.controllers.find((item) => item.id === profile.model_id);
    reactExports.useEffect(() => {
        const active = document.activeElement;
        dialog.current?.showModal();
        return () => active?.focus();
    }, []);
    const save = async () => {
        const result = await run('profile_save', {
            id: profile.id,
            revision,
            changes: {
                nickname: nickname.trim(),
                colorway: colorway || null,
                color,
                preferred_player: player ? Number(player) : null,
            },
        }, 'Save controller label');
        if (result) {
            await refresh();
            close();
        }
    };
    return (jsxRuntimeExports.jsxs("dialog", { ref: dialog, className: "profile-dialog", "aria-labelledby": "edit-controller-title", onCancel: (event) => {
            event.preventDefault();
            close();
        }, children: [jsxRuntimeExports.jsxs("div", { className: "section-heading", children: [jsxRuntimeExports.jsx("h2", { id: "edit-controller-title", children: "Make it yours." }), jsxRuntimeExports.jsx("button", { className: "icon-button", "aria-label": "Close controller editor", onClick: close, children: jsxRuntimeExports.jsx(Icon, { name: "close" }) })] }), jsxRuntimeExports.jsx(ModelImage, { model: model, colorway: colorway }), jsxRuntimeExports.jsx("p", { className: "subtle", children: model?.name || 'Another controller' }), jsxRuntimeExports.jsxs("form", { onSubmit: (event) => {
                    event.preventDefault();
                    void save();
                }, children: [jsxRuntimeExports.jsx(ColorwayPicker, { model: model, value: colorway, onChange: setColorway }), jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsx("span", { children: "Controller name" }), jsxRuntimeExports.jsx("input", { value: nickname, onChange: (event) => setNickname(event.target.value), maxLength: 80, required: true })] }), jsxRuntimeExports.jsx(ColorPicker, { colors: catalog?.colors || { mint: '#4dd6b6' }, value: color, onChange: setColor }), jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsx("span", { children: "Preferred player" }), jsxRuntimeExports.jsxs("select", { value: player, onChange: (event) => setPlayer(event.target.value), children: [jsxRuntimeExports.jsx("option", { value: "", children: "No preference" }), [1, 2, 3, 4].map((number) => (jsxRuntimeExports.jsxs("option", { value: number, children: ["Player ", number] }, number)))] }), jsxRuntimeExports.jsx("small", { children: "A personal label. Steam manages its own player order." })] }), jsxRuntimeExports.jsxs("div", { className: "button-row", children: [jsxRuntimeExports.jsx("button", { type: "button", className: "button secondary", onClick: close, children: "Cancel" }), jsxRuntimeExports.jsx("button", { type: "submit", className: "button primary", disabled: !canChange || !nickname.trim(), children: "Save label" })] })] }), jsxRuntimeExports.jsxs("details", { className: "details", children: [jsxRuntimeExports.jsx("summary", { children: "Controller wake & shortcuts" }), jsxRuntimeExports.jsx(WakeOptions, { profile: profile, onSaved: update, editor: true })] }), jsxRuntimeExports.jsx(FirmwarePanel, { profile: profile }, revision), jsxRuntimeExports.jsxs("details", { className: "details", children: [jsxRuntimeExports.jsx("summary", { children: "Steam player & connection" }), jsxRuntimeExports.jsx("p", { children: "After checking Steam\u2019s controller order, record what you saw." }), jsxRuntimeExports.jsxs("label", { className: "field", children: [jsxRuntimeExports.jsx("span", { children: "Player shown in Steam" }), jsxRuntimeExports.jsxs("select", { value: observed, onChange: (event) => setObserved(event.target.value), children: [jsxRuntimeExports.jsx("option", { value: "", children: "Not checked / clear check" }), [1, 2, 3, 4].map((number) => (jsxRuntimeExports.jsxs("option", { value: number, children: ["Player ", number] }, number)))] })] }), jsxRuntimeExports.jsxs("p", { className: "subtle", children: ["Last check: ", dateLabel(profile.steam_confirmed_at)] }), jsxRuntimeExports.jsx("button", { className: "button secondary small", disabled: !canChange, onClick: async () => {
                            const result = await run('profile_steam_player', {
                                id: profile.id,
                                player: observed ? Number(observed) : null,
                                revision,
                                confirm: true,
                            }, 'Record Steam player');
                            if (result) {
                                await refresh();
                                close();
                            }
                        }, children: "Record my Steam check" }), profile.binding && (jsxRuntimeExports.jsx("button", { className: "text-button", disabled: !canChange, onClick: async () => {
                            const result = await run('profile_save', { id: profile.id, revision, changes: { binding: null } }, 'Unlink controller label');
                            if (result) {
                                await refresh();
                                close();
                            }
                        }, children: "Forget linked connection" }))] }), jsxRuntimeExports.jsx("button", { className: "text-button danger-text", disabled: !canChange, onClick: () => {
                    close();
                    confirm({
                        title: `Remove ${profile.nickname}?`,
                        description: 'This removes the label, its link, automatic launch and button shortcuts. Hardware settings and test history are kept.',
                        button: 'Remove label',
                        danger: true,
                        onConfirm: async () => {
                            const result = await run('profile_delete', { id: profile.id, revision, confirm: true }, 'Remove controller label');
                            if (result)
                                await refresh();
                        },
                    });
                }, children: "Remove this label" })] }));
}

class ApiError extends Error {
    code;
    constructor(code, message) {
        super(message);
        this.code = code;
        this.name = 'ApiError';
    }
}
const OPERATION_PREFIX = 'button-buddy.browser.operation.v1:';
const uuid = (value) => typeof value === 'string' &&
    /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(value);
function envelope(value) {
    if (!object(value) || value.api_version !== 1)
        throw new ApiError('incompatible_response', 'This page and the installed app use different versions. Reopen PudgyPad from your launcher.');
    if (value.ok === true && object(value.result))
        return value;
    if (value.ok === false &&
        object(value.error) &&
        typeof value.error.code === 'string' &&
        typeof value.error.message === 'string')
        return value;
    throw new ApiError('incompatible_response', 'PudgyPad returned an incomplete reply. Refresh the current state before continuing.');
}
function unpack(value) {
    const response = envelope(value);
    if (!response.ok)
        throw new ApiError(response.error.code, response.error.message);
    return response.result;
}
function browserStorage() {
    try {
        return globalThis.localStorage;
    }
    catch {
        return null;
    }
}
function browserSessionStorage() {
    try {
        return globalThis.sessionStorage;
    }
    catch {
        return null;
    }
}
const CSRF_KEY = 'button-buddy.browser.csrf.v1';
/** One key per request avoids lost IDs when another tab writes at the same time.
 * Only request identity is saved; never tokens, parameters, hardware or names. */
class BrowserClient {
    transport;
    store;
    newId;
    pause;
    sessionStore;
    state = {
        connection: 'connecting',
        pending: [],
        storageProblem: false,
        recoveryProblem: true,
    };
    listeners = new Set();
    active = false;
    csrf = null;
    constructor(transport = globalThis.fetch.bind(globalThis), store = browserStorage(), newId = () => crypto.randomUUID(), pause = () => new Promise((resolve) => setTimeout(resolve, 1000)), sessionStore = browserSessionStorage()) {
        this.transport = transport;
        this.store = store;
        this.newId = newId;
        this.pause = pause;
        this.sessionStore = sessionStore;
        try {
            this.csrf = this.sessionStore?.getItem(CSRF_KEY) || null;
        }
        catch {
            /* The launcher can establish a new session. */
        }
        this.reloadPending();
    }
    getSnapshot = () => this.state;
    subscribe = (listener) => {
        this.listeners.add(listener);
        return () => this.listeners.delete(listener);
    };
    update(patch) {
        this.state = { ...this.state, ...patch };
        this.listeners.forEach((fn) => fn());
    }
    change(id, patch) {
        this.update({
            pending: this.state.pending.map((item) => (item.id === id ? { ...item, ...patch } : item)),
        });
    }
    reloadPending = () => {
        if (!this.store)
            return;
        try {
            const pending = [], keys = Array.from({ length: this.store.length }, (_, index) => this.store.key(index));
            let bad = false;
            for (const key of keys) {
                if (!key?.startsWith(OPERATION_PREFIX))
                    continue;
                try {
                    const saved = JSON.parse(this.store.getItem(key) || 'null');
                    if (!object(saved) ||
                        !uuid(saved.id) ||
                        key !== OPERATION_PREFIX + saved.id ||
                        typeof saved.action !== 'string' ||
                        typeof saved.label !== 'string' ||
                        typeof saved.started !== 'number' ||
                        !Number.isFinite(saved.started)) {
                        bad = true;
                        continue;
                    }
                    const live = this.state.pending.find((item) => item.id === saved.id);
                    pending.push({
                        id: saved.id,
                        action: saved.action,
                        label: saved.label,
                        started: saved.started,
                        state: live?.state || 'checking',
                        message: live?.message,
                    });
                }
                catch {
                    bad = true;
                }
            }
            this.update({ pending: pending.sort((a, b) => a.started - b.started), storageProblem: bad });
        }
        catch {
            this.update({ storageProblem: true });
        }
    };
    remember(operation) {
        if (!this.store)
            throw new ApiError('storage_unavailable', 'Allow local site storage in this browser before making changes. PudgyPad needs to remember requests across a reconnect.');
        const raw = JSON.stringify({
            id: operation.id,
            action: operation.action,
            label: operation.label,
            started: operation.started,
        });
        try {
            if (this.store.getItem(OPERATION_PREFIX + operation.id) !== null)
                throw new Error('duplicate request ID');
            this.store.setItem(OPERATION_PREFIX + operation.id, raw);
            if (this.store.getItem(OPERATION_PREFIX + operation.id) !== raw)
                throw new Error('not persisted');
        }
        catch {
            throw new ApiError('storage_unavailable', 'This browser could not save the request ID. Free local site storage, then try again. No change was sent.');
        }
        this.update({ pending: [...this.state.pending, operation] });
    }
    forget(id) {
        try {
            this.store?.removeItem(OPERATION_PREFIX + id);
        }
        catch {
            this.change(id, {
                state: 'outcome_unknown',
                message: 'The result is known, but this browser could not clear its saved request. Allow site storage and check again.',
            });
            return;
        }
        this.update({ pending: this.state.pending.filter((item) => item.id !== id) });
    }
    async acknowledgeStored(id) {
        const receipt = await this.read('operation_ack', { id, confirm: true });
        if (receipt.operation_id !== id || receipt.acknowledged !== true) {
            throw new ApiError('invalid_receipt', 'The app could not acknowledge this request. Check its status again.');
        }
        this.forget(id);
    }
    /** Bookkeeping only, after deliberate review. It never starts/replays work. */
    async acknowledge(id) {
        const item = this.state.pending.find((item) => item.id === id);
        if (item && ['outcome_unknown', 'not_found'].includes(item.state))
            await this.acknowledgeStored(id);
    }
    /** The service is authoritative across browser profiles and port changes. */
    async discoverOperations() {
        this.update({ recoveryProblem: true });
        let cursor = null;
        const visited = new Set();
        do {
            const value = await this.read('operation_list', {
                limit: 100,
                ...(cursor ? { cursor } : {}),
            });
            if (!Array.isArray(value.operations) ||
                value.operations.length > 200 ||
                (value.next_cursor !== null &&
                    (typeof value.next_cursor !== 'string' ||
                        !value.next_cursor ||
                        value.next_cursor.length > 200))) {
                throw new ApiError('invalid_receipt', 'The local request history could not be read. Reopen PudgyPad before making changes.');
            }
            this.reloadPending();
            for (const raw of value.operations) {
                if (!object(raw) ||
                    !uuid(raw.operation_id) ||
                    typeof raw.action !== 'string' ||
                    typeof raw.created_at !== 'number' ||
                    !Number.isFinite(raw.created_at) ||
                    !['queued', 'running', 'completed', 'outcome_unknown', 'not_found'].includes(String(raw.state))) {
                    throw new ApiError('invalid_receipt', 'The local request history returned an incomplete entry. Check again before making changes.');
                }
                if (this.state.pending.some((item) => item.id === raw.operation_id))
                    continue;
                const labels = {
                    profile_save: 'Save controller label',
                    setup_apply: 'Apply TV & Steam setup',
                    console_apply: 'Review console setup in Settings',
                    plex_apply: 'Review Plex HTPC in Settings',
                    wake_apply: 'Apply USB wake settings',
                    settings_save: 'Save preferences',
                    bluetooth_power_on: 'Turn on Bluetooth',
                    bluetooth_scan: 'Look for Bluetooth controllers',
                    bluetooth_connect: 'Connect Bluetooth controller',
                    bluetooth_wake: 'Change Bluetooth controller wake',
                    suspend: 'Test sleep and wake',
                    dependencies_install: 'Install missing tools',
                    verification_record: 'Save test observations',
                    startup: 'Update login recovery',
                    listener: 'Update resume helper',
                    receiver: 'Update controller shortcut',
                };
                this.remember({
                    id: raw.operation_id,
                    action: raw.action,
                    label: labels[raw.action] || 'Previous setup action',
                    started: raw.created_at * 1000,
                    state: raw.state === 'completed' ? 'checking' : raw.state,
                });
            }
            cursor = value.next_cursor;
            if (cursor && visited.has(cursor))
                throw new ApiError('invalid_receipt', 'The local request history repeated a page. Check it again before making changes.');
            if (cursor)
                visited.add(cursor);
        } while (cursor);
        this.update({ recoveryProblem: false });
    }
    async http(path, body) {
        const controller = new AbortController(), timer = setTimeout(() => controller.abort(), 20000);
        try {
            const response = await this.transport(path, {
                method: 'POST',
                credentials: 'same-origin',
                cache: 'no-store',
                redirect: 'error',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Button-Buddy-Client': '1',
                    ...(path === '/api/request' && this.csrf ? { 'X-Button-Buddy-CSRF': this.csrf } : {}),
                },
                body: JSON.stringify(body),
                signal: controller.signal,
            });
            if (response.status === 401) {
                this.csrf = null;
                try {
                    this.sessionStore?.removeItem(CSRF_KEY);
                }
                catch {
                    /* Never reuse the in-memory proof after rejection. */
                }
                this.update({ connection: 'expired' });
                throw new ApiError('session_expired', 'This local session has ended. Reopen PudgyPad from your desktop launcher to continue.');
            }
            const value = await response.json();
            this.update({ connection: 'ready' });
            return { status: response.status, value };
        }
        catch (error) {
            if (error instanceof ApiError)
                throw error;
            this.update({ connection: 'offline' });
            throw new ApiError('connection_lost', 'The local app is not responding. Reopen it from your launcher, then check the request status here. Changes are never repeated automatically.');
        }
        finally {
            clearTimeout(timer);
        }
    }
    async session(token) {
        if (token) {
            const response = await this.http('/api/session', { token });
            if (response.status !== 200 ||
                !object(response.value) ||
                response.value.ok !== true ||
                typeof response.value.csrf_token !== 'string' ||
                response.value.csrf_token.length < 32) {
                throw new ApiError('session_failed', 'Could not open this local session. Launch PudgyPad again.');
            }
            this.csrf = response.value.csrf_token;
            try {
                this.sessionStore?.setItem(CSRF_KEY, this.csrf);
            }
            catch {
                /* In-memory proof is sufficient until this tab closes. */
            }
        }
        await this.read('status');
    }
    async read(action, parameters = {}) {
        const response = await this.http('/api/request', { api_version: 1, action, parameters });
        return unpack(response.value);
    }
    async receipt(id) {
        const value = await this.read('operation_status', { id });
        if (value.operation_id !== id ||
            !['queued', 'running', 'completed', 'outcome_unknown', 'not_found'].includes(String(value.state))) {
            throw new ApiError('invalid_receipt', 'The saved request could not be matched to its result. Check its status again before making another change.');
        }
        if (value.state === 'completed') {
            const result = envelope(value.result);
            await this.acknowledgeStored(id);
            return unpack(result);
        }
        this.change(id, { state: value.state });
        return null;
    }
    async reconcile() {
        this.reloadPending();
        await this.discoverOperations();
        const outcomes = [];
        for (const item of [...this.state.pending]) {
            try {
                const result = await this.receipt(item.id);
                outcomes.push({ id: item.id, ...(result ? { result } : {}) });
            }
            catch (error) {
                outcomes.push({
                    id: item.id,
                    error: error instanceof Error ? error.message : 'Could not check this request.',
                });
            }
        }
        return outcomes;
    }
    async mutate(action, parameters = {}, label = 'Update setup') {
        this.reloadPending();
        if (this.active ||
            this.state.pending.length ||
            this.state.storageProblem ||
            this.state.recoveryProblem)
            throw new ApiError('operation_pending', 'Check the previous request and review its outcome before making another change.');
        if (this.state.connection !== 'ready')
            throw new ApiError('connection_required', 'Reconnect to the local app before making changes.');
        const id = this.newId();
        if (!uuid(id))
            throw new ApiError('invalid_id', 'This browser could not create a safe request ID. Use a current browser.');
        this.remember({ id, action, label, started: Date.now(), state: 'queued' });
        this.active = true;
        try {
            const response = await this.http('/api/request', {
                api_version: 1,
                action,
                parameters: { ...parameters, operation_id: id },
            });
            const reply = envelope(response.value);
            // A generic HTTP/API error is not a durable receipt. Keep the ID until
            // operation_status confirms completion or the user reviews an unknown.
            if (!reply.ok)
                return unpack(reply);
            if (response.status !== 202 ||
                reply.result.operation_id !== id ||
                !['queued', 'running', 'completed', 'outcome_unknown', 'not_found'].includes(String(reply.result.state))) {
                throw new ApiError('invalid_receipt', 'The app did not confirm this request. Check its status before making another change.');
            }
            for (let polls = 0; polls < 600; polls++) {
                const result = await this.receipt(id);
                if (result)
                    return result;
                const pending = this.state.pending.find((item) => item.id === id);
                if (!pending || ['outcome_unknown', 'not_found'].includes(pending.state)) {
                    throw new ApiError('outcome_unknown', 'This request has no confirmed outcome. Review the current setup before deliberately making another change.');
                }
                await this.pause();
            }
            throw new ApiError('operation_waiting', 'This action is taking longer than expected. Check its status below; it will not be sent again.');
        }
        finally {
            this.active = false;
        }
    }
}
/** Remove the launch secret before any asynchronous work or UI is rendered. */
function takeLaunchToken(location, history) {
    const token = new URLSearchParams(location.hash.replace(/^#/, '')).get('token');
    if (location.hash)
        history.replaceState(null, '', location.pathname + location.search);
    return token;
}

// Do this before rendering or starting any asynchronous work. Launch secrets
// never enter storage, error text, resource URLs, logs or browser history.
const token = takeLaunchToken(window.location, window.history);
const client = new BrowserClient();
const session = client.session(token);
// Attach immediately: initial failure is presented by App, not an unhandled
// promise rejection in the console before React mounts.
void session.catch(() => { });
const root = document.getElementById('root');
if (root)
    clientExports.createRoot(root).render(jsxRuntimeExports.jsx(ErrorBoundary, { children: jsxRuntimeExports.jsx(App, { client: client, session: session }) }));
