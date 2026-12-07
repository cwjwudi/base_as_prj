FUNCTION_BLOCK DemoScale (*Linear scaling and clamping demo FB following coding-spec.md*)
	VAR_INPUT
		Enable : BOOL; (*[Enable] Level enable; FALSE clears outputs*)
		Update : BOOL; (*[Enable-Execute] Rising edge latches Parameters*)
		Parameters : DemoScaleParType; (*Scaling configuration latched on Enable/Update rising edge*)
		Input : REAL; (*[Enable] Real-time process value read every cycle*)
	END_VAR
	VAR_OUTPUT
		Active : BOOL; (*TRUE when enabled with valid parameters*)
		UpdateDone : BOOL; (*Held TRUE after Update succeeds until Update drops FALSE*)
		Error : BOOL; (*TRUE when parameter validation fails*)
		StatusID : DINT; (*32-bit status/error code*)
		Output : REAL; (*Scaled output value*)
		Clamped : BOOL; (*TRUE when output is limited by [OutMin, OutMax]*)
	END_VAR
	VAR
		Internal : DemoScaleInternalType; (*Internal state*)
	END_VAR
END_FUNCTION_BLOCK
