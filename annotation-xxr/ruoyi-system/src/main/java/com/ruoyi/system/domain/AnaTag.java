/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/11/17
 * @Time        : 17:48
 * @Description :
 */
package com.ruoyi.system.domain;

import com.ruoyi.common.core.domain.BaseEntity;
import lombok.Data;

import java.util.List;

@Data
public class AnaTag extends BaseEntity {
    private Long id;
    private String name;
    private String description;

}
