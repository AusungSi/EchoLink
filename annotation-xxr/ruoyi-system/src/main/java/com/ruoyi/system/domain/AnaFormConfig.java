/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/12/8
 * @Time        : 19:58
 * @Description :
 */
package com.ruoyi.system.domain;

import com.baomidou.mybatisplus.annotation.TableField;
import com.ruoyi.common.core.domain.BaseEntity;
import lombok.Data;

import java.util.List;

@Data
public class AnaFormConfig  {
    @Data
    public static class AnaMarkedFormConfigData{
        String name;
        String type;
        Boolean marked;
        List<String> options;
        Long selectClass;
    }
    Long id;
    String configName;
    String formConfig;
    Long userId;
    String type;

    @TableField(exist = false)
    List<AnaClass> selectClass;
}
