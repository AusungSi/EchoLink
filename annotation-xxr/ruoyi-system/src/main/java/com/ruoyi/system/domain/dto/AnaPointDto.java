package com.ruoyi.system.domain.dto;

import com.ruoyi.common.annotation.Excel;
import lombok.Getter;
import lombok.Setter;

/**
 * Created by Administrator on 2023/7/10.
 */
@Getter
@Setter
public class AnaPointDto {

    private Long id;

    /** x坐标 */
    private String coordX;

    /** y坐标 */
    private String coordY;

    /** 高度 */
    private String height;

    /** 宽度 */
    private String width;

}
