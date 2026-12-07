/********************************************************************
 * COPYRIGHT -- p000_base_as_prj Demo Test Harness
 ********************************************************************
 * Program: ScaleTest
 * File: Main.c
 * Created: 2026-12-07
 * Description: L3 test driver for DemoLib/DemoScale
 ********************************************************************/

#include <bur/plctypes.h>

#ifdef _DEFAULT_INCLUDES
	#include <AsDefault.h>
#endif

void _INIT ProgramInit(void)
{
	gScaleTest.Enable = 0;
	gScaleTest.Update = 0;
	gScaleTest.Parameters.InMin = 0.0f;
	gScaleTest.Parameters.InMax = 100.0f;
	gScaleTest.Parameters.OutMin = 0.0f;
	gScaleTest.Parameters.OutMax = 10.0f;
	gScaleTest.Parameters.ClampEnable = 1;
	gScaleTest.Input = 0.0f;
	gScaleTest.CycleCount = 0U;
}

void _CYCLIC ProgramCyclic(void)
{
	fbScale.Enable = gScaleTest.Enable;
	fbScale.Update = gScaleTest.Update;
	fbScale.Parameters = gScaleTest.Parameters;
	fbScale.Input = gScaleTest.Input;

	DemoScale(&fbScale);

	gScaleTest.Active = fbScale.Active;
	gScaleTest.UpdateDone = fbScale.UpdateDone;
	gScaleTest.Error = fbScale.Error;
	gScaleTest.StatusID = fbScale.StatusID;
	gScaleTest.Output = fbScale.Output;
	gScaleTest.Clamped = fbScale.Clamped;
	gScaleTest.CycleCount++;
}

void _EXIT ProgramExit(void)
{
}
