TYPE
	DemoTestCtrl_typ : STRUCT
		Enable : BOOL;
		Update : BOOL;
		Parameters : DemoScaleParType;
		Input : REAL;
		Active : BOOL;
		UpdateDone : BOOL;
		Error : BOOL;
		StatusID : DINT;
		Output : REAL;
		Clamped : BOOL;
		CycleCount : UDINT;
	END_STRUCT;
END_TYPE
