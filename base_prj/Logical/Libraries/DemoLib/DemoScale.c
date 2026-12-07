/********************************************************************
 * COPYRIGHT -- p000_base_as_prj Demo Library
 ********************************************************************
 * Library: DemoLib
 * File: DemoScale.c
 * Created: 2026-12-07
 * Description: Linear scaling & clamping demo FB (Skeleton B + Single Exit)
 ********************************************************************/

#include <bur/plctypes.h>
#include <DemoLib.h>

static signed long ValidateScalePar(const DemoScaleParType* pPar)
{
	if (pPar->InMax <= pPar->InMin)
	{
		return demoERR_INVALID_RANGE;
	}
	if ((pPar->ClampEnable != 0) && (pPar->OutMax < pPar->OutMin))
	{
		return demoERR_INVALID_OUT_LIMIT;
	}
	return demoERR_NONE;
}

static float ComputeScaledOutput(const DemoScaleParType* pPar, float inputVal, plcbit* pClamped)
{
	float frac = (inputVal - pPar->InMin) / (pPar->InMax - pPar->InMin);
	float result = pPar->OutMin + (frac * (pPar->OutMax - pPar->OutMin));

	*pClamped = 0;
	if (pPar->ClampEnable != 0)
	{
		if (result < pPar->OutMin)
		{
			result = pPar->OutMin;
			*pClamped = 1;
		}
		else if (result > pPar->OutMax)
		{
			result = pPar->OutMax;
			*pClamped = 1;
		}
	}
	return result;
}

void DemoScale(struct DemoScale* inst)
{
	plcbit enableRise;
	plcbit updateRise;
	plcbit outActive = 0;
	plcbit outUpdateDone = 0;
	plcbit outError = 0;
	plcbit outClamped = 0;
	signed long outStatus = demoERR_NONE;
	float outValue = 0.0f;

	if (inst == 0)
	{
		return;
	}

	enableRise = (inst->Enable != 0) && (inst->Internal.EnableOld == 0);
	updateRise = (inst->Update != 0) && (inst->Internal.UpdateOld == 0);
	inst->Internal.EnableOld = inst->Enable;
	inst->Internal.UpdateOld = inst->Update;

	if (inst->Enable == 0)
	{
		inst->Internal.ParValid = 0;
		inst->Internal.UpdateDoneLatched = 0;
		inst->Internal.LastParStatus = demoERR_NONE;
	}
	else
	{
		if (inst->Update == 0)
		{
			inst->Internal.UpdateDoneLatched = 0;
		}

		if (enableRise || updateRise)
		{
			signed long parStatus = ValidateScalePar(&inst->Parameters);
			if (parStatus == demoERR_NONE)
			{
				inst->Internal.ActivePar = inst->Parameters;
				inst->Internal.ParValid = 1;
				inst->Internal.LastParStatus = demoERR_NONE;
				if (updateRise)
				{
					inst->Internal.UpdateDoneLatched = 1;
				}
			}
			else
			{
				inst->Internal.ParValid = 0;
				inst->Internal.UpdateDoneLatched = 0;
				inst->Internal.LastParStatus = parStatus;
				outError = 1;
				outStatus = parStatus;
			}
		}

		if ((outError == 0) && (inst->Internal.ParValid != 0))
		{
			outActive = 1;
			outValue = ComputeScaledOutput(&inst->Internal.ActivePar, inst->Input, &outClamped);
		}
		else if (outError == 0)
		{
			outError = 1;
			outStatus = (inst->Internal.LastParStatus != demoERR_NONE) ?
			            inst->Internal.LastParStatus : demoERR_INVALID_RANGE;
		}

		outUpdateDone = (inst->Update != 0) && (inst->Internal.UpdateDoneLatched != 0);
	}

	inst->Active = outActive;
	inst->UpdateDone = outUpdateDone;
	inst->Error = outError;
	inst->StatusID = outStatus;
	inst->Output = outValue;
	inst->Clamped = outClamped;
}
