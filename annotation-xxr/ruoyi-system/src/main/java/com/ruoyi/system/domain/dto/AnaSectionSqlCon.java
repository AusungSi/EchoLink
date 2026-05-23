/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/12/19
 * @Time        : 16:48
 * @Description :
 */
package com.ruoyi.system.domain.dto;

import com.ruoyi.system.domain.AnaSection;
import lombok.Data;

import java.util.List;

@Data
public class AnaSectionSqlCon extends AnaSection {
    List<String> urls;
}
