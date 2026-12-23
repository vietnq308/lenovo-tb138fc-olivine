	/* Lenovo TB138FC, 2026-12-23. A missing DVFS rate is unknown.
	 * Do not infer a core or interconnect rate from the architected timer.
	 * Only a missing or smaller-than-timer bus needs this special case.
	 * A ratio of 0/1 indicates unavailable in the diagnostic consumer. */
	if (gPEClockFrequencyInfo.bus_clock_rate_hz == 0 ||
	    gPEClockFrequencyInfo.dec_clock_rate_hz == 0 ||
	    gPEClockFrequencyInfo.bus_clock_rate_hz < gPEClockFrequencyInfo.dec_clock_rate_hz) {
		gPEClockFrequencyInfo.bus_to_cpu_rate_num = 0;
		gPEClockFrequencyInfo.bus_to_cpu_rate_den = 1;
		gPEClockFrequencyInfo.bus_to_dec_rate_num = 0;
		gPEClockFrequencyInfo.bus_to_dec_rate_den = 1;
		return;
	}
