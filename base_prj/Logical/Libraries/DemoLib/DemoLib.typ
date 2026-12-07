TYPE
	DemoScaleParType : STRUCT
		InMin : REAL; (*Input range minimum*)
		InMax : REAL; (*Input range maximum, must be > InMin*)
		OutMin : REAL; (*Output range minimum*)
		OutMax : REAL; (*Output range maximum*)
		ClampEnable : BOOL; (*TRUE: clamp Output to [OutMin, OutMax]*)
	END_STRUCT;
	DemoScaleInternalType : STRUCT
		EnableOld : BOOL; (*Previous cycle Enable state*)
		UpdateOld : BOOL; (*Previous cycle Update state*)
		ParValid : BOOL; (*TRUE when ActivePar passed validation*)
		UpdateDoneLatched : BOOL; (*Latched UpdateDone flag until Update drops FALSE*)
		LastParStatus : DINT; (*Last parameter validation StatusID*)
		ActivePar : DemoScaleParType; (*Latched active parameter set*)
	END_STRUCT;
END_TYPE
