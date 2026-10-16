/* Current DEC-049 component probe; not live report acceptance. */
'use strict';
require('./current_rate_component_browser').run('component').catch(error=>{console.error(error);process.exitCode=1;});
