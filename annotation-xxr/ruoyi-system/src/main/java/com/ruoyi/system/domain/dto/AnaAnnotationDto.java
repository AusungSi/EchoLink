package com.ruoyi.system.domain.dto;

import com.ruoyi.common.annotation.Excel;
import com.ruoyi.system.domain.AnaAnnotation;
import lombok.Getter;
import lombok.Setter;

import java.util.List;

/**
 * Created by Administrator on 2023/7/10.
 */
@Getter
@Setter
public class AnaAnnotationDto {

    private Long id;
    //    @Excel(name = "点类型")
    private Integer pointType;
    //    @Excel(name = "标记类型")
    private Integer annotationType;
    //    @Excel(name = "放大倍数")
    private Integer magnification;
    //    @Excel(name = "标记颜色")
    private String color;
//    @Excel(name = "问题类型")
    private String questionType;
    private String jsonData;


    /**
     * 点list
     */
    private List<AnaPointDto> anaPointDtos;
}
