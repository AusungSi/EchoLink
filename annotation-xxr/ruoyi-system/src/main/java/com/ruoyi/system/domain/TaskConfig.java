/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2024/5/28
 * @Time        : 下午1:37
 * @Description :
 */
package com.ruoyi.system.domain;

import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;
import lombok.EqualsAndHashCode;

import java.util.List;
import java.util.Set;

@Data
@TableName("task_config")
public class TaskConfig {
    @Data
    public static class AnaFormConfigMarked {
        private String featureMethod;
        private String modeName;
        private Long markedFormConfigId;
        private AnaFormConfig markedFormConfig;
    }
    Long id;
    String name;
    String type;
    String config;
    @TableField(value = "info_form_config_id")
    Long infoFormConfigId;

    String methods;
    String preprocess;
    String visualizations;
    @TableField(value = "marked_form_configs_json")
    String markedFormConfigsJSON;
    Long userId;
    @TableField(exist = false)
    AnaFormConfig infoFormConfig;
    @TableField(exist = false)
    List<AnaFormConfigMarked> markedFormConfigs;

    @TableField(exist = false)
    List<AnaClass> classes;

}
