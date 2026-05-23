package com.ruoyi.system.domain.dto;

import com.ruoyi.common.annotation.Excel;
import lombok.Getter;
import lombok.Setter;

import javax.validation.constraints.NotNull;
import java.util.List;

/**
 * Created by Administrator on 2023/7/10.
 */
@Getter
@Setter
public class AnaAnnotationParam {

    /**
     * 切片id
     */
    @NotNull
    private Long sectionId;

    /**
     * 标记list
     */
    private List<AnaAnnotationDto> annotationDtoList;

    /**
     * 表单
     */
    private AnaFormDto anaFormDto;

}
