package com.ruoyi.system.domain.dto;

import com.ruoyi.common.annotation.Excel;
import lombok.Getter;
import lombok.Setter;

/**
 * 表单
 * Created by Administrator on 2023/7/11.
 */
@Getter
@Setter
public class AnaFormDto {


    private Long id;
    /** 患者id */
    private Long patientId;
    private String jsonData;


}
