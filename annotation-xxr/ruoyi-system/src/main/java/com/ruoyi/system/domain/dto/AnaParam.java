package com.ruoyi.system.domain.dto;

import com.ruoyi.common.annotation.Excel;
import lombok.Getter;
import lombok.Setter;

import javax.validation.constraints.NotNull;
import java.util.List;

@Getter
@Setter
public class AnaParam {

//    @Excel(name = "患者id")
    @NotNull
    private Long patientId;
//    @Excel(name = "标注状态,( 0:未标注，1:已标注 )")
    @NotNull
    private String annotationState;

    private List<AnaAnnotationParam> list;
    private List<Long> delAnaAnnotationIds;
}
